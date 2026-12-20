/* LGD Lab browser verifier — a dependency-free port of lab-v0/claim_outcome.py.
 *
 * It runs only in the browser (no fetch, no upload, no telemetry). The caller
 * supplies the receipt, the requirement and the public signer registry.
 * Ed25519 verification uses WebCrypto; where the browser lacks Ed25519 the
 * result is NOT EVALUABLE for signed receipts rather than pretending to pass.
 */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.LGDVerify = api;
}(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var GATE_ORDER = ["receipt_integrity", "scope_match", "evidence_level", "independence", "freshness"];
  var RANKS = { E0: 0, E1: 1, E2: 2, E3: 3, E4: 4 };

  function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  // RFC 8785 over the JSON value domain we accept here. JSON.stringify gives
  // ECMAScript Number::toString and JSON string escaping; JS string comparison
  // orders keys by UTF-16 code unit, as RFC 8785 requires.
  function canonicalize(value) {
    if (value === null) return "null";
    if (typeof value === "boolean") return value ? "true" : "false";
    if (typeof value === "number") {
      if (!Number.isFinite(value)) throw new Error("NaN and Infinity are not valid JSON");
      return JSON.stringify(value);
    }
    if (typeof value === "string") return JSON.stringify(value);
    if (Array.isArray(value)) return "[" + value.map(canonicalize).join(",") + "]";
    if (isPlainObject(value)) {
      return "{" + Object.keys(value).sort().map(function (key) {
        return JSON.stringify(key) + ":" + canonicalize(value[key]);
      }).join(",") + "}";
    }
    throw new Error("unsupported JSON value type: " + typeof value);
  }

  function toHex(buffer) {
    return Array.prototype.map.call(new Uint8Array(buffer), function (b) {
      return b.toString(16).padStart(2, "0");
    }).join("");
  }

  async function sha256Hex(text) {
    var subtle = (globalThis.crypto && globalThis.crypto.subtle) || null;
    if (!subtle) throw new Error("WebCrypto is unavailable (secure context required)");
    var bytes = new TextEncoder().encode(text);
    return toHex(await subtle.digest("SHA-256", bytes));
  }

  function b64ToBytes(text) {
    if (typeof text !== "string" || !/^[A-Za-z0-9+/]*={0,2}$/.test(text) || text.length % 4 !== 0) {
      throw new Error("invalid base64");
    }
    var raw = atob(text);
    var out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }

  async function verifyEd25519(digestHex, signatureB64, publicKeyB64) {
    var subtle = (globalThis.crypto && globalThis.crypto.subtle) || null;
    if (!subtle) throw new Error("WebCrypto is unavailable (secure context required)");
    var publicKey = await subtle.importKey("raw", b64ToBytes(publicKeyB64), { name: "Ed25519" }, false, ["verify"]);
    var sig = b64ToBytes(signatureB64);
    var message = (function (hex) {
      var out = new Uint8Array(hex.length / 2);
      for (var i = 0; i < out.length; i++) out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
      return out;
    }(digestHex));
    try {
      return await subtle.verify("Ed25519", publicKey, sig, message);
    } catch (err) {
      return false;
    }
  }

  function signerMap(signersDoc) {
    var out = {};
    if (signersDoc && Array.isArray(signersDoc.signers)) {
      signersDoc.signers.forEach(function (s) { if (s && s.key_id) out[s.key_id] = s; });
    }
    return out;
  }

  // Returns {errors: string[], unknown?: string}. unknown means the signature
  // could not be checked here (unsupported browser), not that it is invalid.
  async function checkIntegrity(receipt, signers) {
    var errors = [];
    if (!isPlainObject(receipt)) return { errors: ["integrity: receipt is not an object"] };
    var integ = receipt.integrity;
    if (!isPlainObject(integ)) return { errors: ["integrity: missing; receipt is not self-describing"] };
    if (integ.canonicalization !== "RFC8785") errors.push("integrity: canonicalization must be 'RFC8785'");
    var body = {};
    Object.keys(receipt).forEach(function (k) { if (k !== "integrity") body[k] = receipt[k]; });
    var expected;
    try { expected = await sha256Hex(canonicalize(body)); }
    catch (err) { return { errors: ["integrity: cannot canonicalize receipt (" + err.message + ")"] }; }
    var declared = integ.payload_sha256;
    if (typeof declared !== "string" || !/^[0-9a-f]{64}$/.test(declared)) {
      errors.push("integrity: payload_sha256 must be 64 lowercase hex characters");
    } else if (declared !== expected) {
      errors.push("integrity: payload_sha256 mismatch (body changed or digest stale)");
    }
    var sig = integ.signature;
    if (!isPlainObject(sig)) {
      errors.push("integrity: signature block missing");
      return { errors: errors };
    }
    var state = sig.state;
    if (state === "unsigned") {
      if (sig.verified !== false) errors.push("integrity: unsigned signature must have verified: false");
      return { errors: errors };
    }
    if (state !== "signed") {
      errors.push("integrity: signature state '" + state + "' is not supported (expected unsigned or signed)");
      return { errors: errors };
    }
    if (Object.prototype.hasOwnProperty.call(sig, "verified")) errors.push("integrity: signature must not self-assert verified; verification is computed by check_integrity");
    if (sig.alg !== "Ed25519") errors.push("integrity: signed signature alg must be 'Ed25519'");
    if (typeof sig.key_id !== "string" || !sig.key_id) { errors.push("integrity: signed signature needs a key_id"); return { errors: errors }; }
    if (typeof sig.signature !== "string" || !sig.signature) { errors.push("integrity: signed signature needs a signature value"); return { errors: errors }; }
    var signer = (signers || {})[sig.key_id];
    if (!isPlainObject(signer)) { errors.push("integrity: signature key_id '" + sig.key_id + "' is not in the signer registry"); return { errors: errors }; }
    if (signer.alg !== "Ed25519") { errors.push("integrity: signer '" + sig.key_id + "' alg is not 'Ed25519'"); return { errors: errors }; }
    var subtle = globalThis.crypto && globalThis.crypto.subtle;
    if (!subtle) return { errors: errors, unknown: "WebCrypto is unavailable; signature was not checked" };
    try {
      var ok = await verifyEd25519(expected, sig.signature, signer.public_key);
      if (!ok) errors.push("integrity: Ed25519 signature verification failed for key_id '" + sig.key_id + "'");
    } catch (err) {
      // Missing Ed25519 support or bad public key is an unmeasured input, not proof of tampering.
      return { errors: errors, unknown: "browser cannot verify Ed25519 signatures (" + err.message + "); use the lgd-lab CLI" };
    }
    return { errors: errors };
  }

  function gate(name, status, detail) { return { name: name, status: status, detail: detail }; }

  function scopeLeaves(scope, prefix, out) {
    Object.keys(scope).forEach(function (key) {
      var value = scope[key];
      var path = prefix.concat([key]);
      if (isPlainObject(value)) scopeLeaves(value, path, out);
      else out.push({ path: path, value: value });
    });
    return out;
  }

  function sameJson(a, b) {
    try { return canonicalize(a) === canonicalize(b); } catch (err) { return false; }
  }

  function parseIsoDate(value) {
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
    var parts = value.split("-").map(Number);
    var stamp = Date.UTC(parts[0], parts[1] - 1, parts[2]);
    var d = new Date(stamp);
    if (d.getUTCFullYear() !== parts[0] || d.getUTCMonth() + 1 !== parts[1] || d.getUTCDate() !== parts[2]) return null;
    return stamp;
  }

  async function evaluateClaim(receipt, requirement, signers) {
    var gates = [];
    var blocking = null;
    var outcome = null;
    if (!isPlainObject(receipt)) receipt = {};
    if (!isPlainObject(requirement)) requirement = {};

    // 1. Receipt integrity.
    var integ = await checkIntegrity(receipt, signers);
    if (integ.unknown) {
      gates.push(gate("receipt_integrity", "NOT_EVALUATED", integ.unknown));
      blocking = "receipt_integrity"; outcome = "NOT EVALUABLE";
    } else if (integ.errors.length) {
      gates.push(gate("receipt_integrity", "FAIL", integ.errors.join("; ")));
      blocking = "receipt_integrity"; outcome = "REFUSE";
    } else {
      gates.push(gate("receipt_integrity", "PASS", "payload_sha256 and Ed25519 signature verify; authorship is not truth"));
    }

    // 2. Scope.
    if (blocking === null) {
      var scope = requirement.scope;
      if (scope === undefined || scope === null) {
        gates.push(gate("scope_match", "PASS", "no structured scope requirement declared"));
      } else if (!isPlainObject(scope) || Object.keys(scope).length === 0) {
        gates.push(gate("scope_match", "NOT_EVALUATED", "scope must be a non-empty object"));
        blocking = "scope_match"; outcome = "NOT EVALUABLE";
      } else {
        var scopeErrors = [];
        scopeLeaves(scope, [], []).forEach(function (leaf) {
          var cur = receipt, found = true;
          for (var i = 0; i < leaf.path.length; i++) {
            if (isPlainObject(cur) && Object.prototype.hasOwnProperty.call(cur, leaf.path[i])) cur = cur[leaf.path[i]];
            else { found = false; break; }
          }
          var label = leaf.path.map(String).join(".");
          if (!found) scopeErrors.push("missing scope field " + label);
          else if (!sameJson(cur, leaf.value)) scopeErrors.push("scope field " + label + " does not match");
        });
        if (scopeErrors.length) {
          gates.push(gate("scope_match", "NOT_EVALUATED", scopeErrors.join("; ").slice(0, 700)));
          blocking = "scope_match"; outcome = "NOT EVALUABLE";
        } else gates.push(gate("scope_match", "PASS", "all declared scope fields match the receipt"));
      }
    }

    // 3. Evidence level.
    if (blocking === null) {
      var required = requirement.required_evidence_level === undefined ? "E0" : requirement.required_evidence_level;
      var have = receipt.evidence_level;
      if (!Object.prototype.hasOwnProperty.call(RANKS, required) || !Object.prototype.hasOwnProperty.call(RANKS, have)) {
        gates.push(gate("evidence_level", "NOT_EVALUATED", "unrecognised evidence level: have=" + JSON.stringify(have) + " required=" + JSON.stringify(required)));
        blocking = "evidence_level"; outcome = "NOT EVALUABLE";
      } else if (RANKS[have] < RANKS[required]) {
        gates.push(gate("evidence_level", "NOT_EVALUATED", "receipt has " + have + ", requirement is " + required + "; absence of evidence is not a pass"));
        blocking = "evidence_level"; outcome = "NOT EVALUABLE";
      } else gates.push(gate("evidence_level", "PASS", "receipt has " + have + ", requirement is " + required));
    }

    // 4. Independence.
    if (blocking === null) {
      if (!requirement.require_independent) {
        gates.push(gate("independence", "PASS", "independent reproduction was not required for this claim"));
      } else if (receipt.independence && receipt.independence.independent === true) {
        gates.push(gate("independence", "PASS", "receipt declares an independent run"));
      } else {
        gates.push(gate("independence", "NOT_EVALUATED", "an independent run is required; the receipt does not declare one"));
        blocking = "independence"; outcome = "NOT EVALUABLE";
      }
    }

    // 5. Freshness.
    if (blocking === null) {
      var asOf = parseIsoDate(requirement.as_of);
      var until = parseIsoDate(requirement.valid_until);
      if (asOf === null || until === null) {
        gates.push(gate("freshness", "NOT_EVALUATED", "as_of and valid_until must be ISO dates to assess freshness"));
        blocking = "freshness"; outcome = "NOT EVALUABLE";
      } else if (asOf > until) {
        gates.push(gate("freshness", "FAIL", "as_of " + requirement.as_of + " is after valid_until " + requirement.valid_until));
        blocking = "freshness"; outcome = "STALE";
      } else gates.push(gate("freshness", "PASS", "as_of " + requirement.as_of + " is on or before valid_until " + requirement.valid_until));
    }

    if (blocking !== null) {
      for (var i = gates.length; i < GATE_ORDER.length; i++) {
        gates.push(gate(GATE_ORDER[i], "NOT_EVALUATED", "not reached: blocked by " + blocking));
      }
    }
    if (outcome === null) outcome = "ALLOW";
    var nextAction;
    if (blocking === null) nextAction = "all declared gates passed for this requirement; obtain an explicit authorisation before relying — an ALLOW outcome is not an entitlement";
    else if (blocking === "receipt_integrity") nextAction = "provide an intact, correctly signed receipt; a changed body or an invalid signature is not repaired by argument";
    else if (blocking === "scope_match") nextAction = "obtain a receipt whose subject/version/scope matches the declared requirement; a receipt about another subject or commit does not support this claim";
    else if (blocking === "evidence_level") nextAction = "submit evidence at the required level (E3+ requires an independent rerun), then evaluate this claim again";
    else if (blocking === "independence") nextAction = "add a declaration of independent reproduction, or drop the independence requirement if this use does not need it; otherwise the result stays NOT EVALUABLE";
    else if (blocking === "freshness") nextAction = "re-evaluate with an as_of inside the declared validity window, or issue a fresh requirement; do not present an expired result as ALLOW";
    else nextAction = "inspect first_blocking_gate and supply the missing evidence it names";

    return {
      schema: "lgd-lab-claim-outcome/0.1",
      claim_id: requirement.claim_id === undefined ? null : requirement.claim_id,
      claim: requirement.claim === undefined ? null : requirement.claim,
      receipt_id: receipt.report_id === undefined ? null : receipt.report_id,
      outcome: outcome,
      first_blocking_gate: blocking,
      gates: gates,
      next_action: nextAction,
      not_claimed: [
        "a check outcome is not an authorisation or a release decision",
        "this does not prove the claim beyond the gates named here",
        "a valid signature proves authorship of this digest only; it is not truth or authority",
        "not a certification, accreditation or independent third-party review"
      ]
    };
  }

  return {
    GATE_ORDER: GATE_ORDER, RANKS: RANKS, canonicalize: canonicalize,
    sha256Hex: sha256Hex, signerMap: signerMap, checkIntegrity: checkIntegrity,
    evaluateClaim: evaluateClaim
  };
}));

/* Generated from lab-v0/claim_outcome.py on 2026-12-20. */
window.LGD_DATA = {
  "updated": "2026-12-20",
  "labMain": "40242ac",
  "receiptId": "LAB-20261219-0001",
  "scenarios": [
    {
      "key": "allow",
      "label": "要求 E2 / 内部评审 / 有效期内",
      "outcome": "ALLOW",
      "requirement": {
        "claim_id": "EXPLORER-ALLOW",
        "claim": "LAB-20261219-0001 may be used as E2 evidence for this internal review before 2026-12-31",
        "required_evidence_level": "E2",
        "require_independent": false,
        "as_of": "2026-12-20",
        "valid_until": "2026-12-31",
        "scope": {
          "subject": {
            "project_id": "SynomosAI/open-review-bench"
          }
        }
      },
      "result": {
        "schema": "lgd-lab-claim-outcome/0.1",
        "claim_id": "EXPLORER-ALLOW",
        "claim": "LAB-20261219-0001 may be used as E2 evidence for this internal review before 2026-12-31",
        "receipt_id": "LAB-20261219-0001",
        "outcome": "ALLOW",
        "first_blocking_gate": null,
        "gates": [
          {
            "name": "receipt_integrity",
            "status": "PASS",
            "detail": "payload_sha256 and Ed25519 signature verify; authorship is not truth"
          },
          {
            "name": "scope_match",
            "status": "PASS",
            "detail": "all declared scope fields match the receipt"
          },
          {
            "name": "evidence_level",
            "status": "PASS",
            "detail": "receipt has E2, requirement is E2"
          },
          {
            "name": "independence",
            "status": "PASS",
            "detail": "independent reproduction was not required for this claim"
          },
          {
            "name": "freshness",
            "status": "PASS",
            "detail": "as_of 2026-12-20 is on or before valid_until 2026-12-31"
          }
        ],
        "next_action": "all declared gates passed for this requirement; obtain an explicit authorisation before relying — an ALLOW outcome is not an entitlement",
        "not_claimed": [
          "a check outcome is not an authorisation or a release decision",
          "this does not prove the claim beyond the gates named here",
          "a valid signature proves authorship of this digest only; it is not truth or authority",
          "not a certification, accreditation or independent third-party review"
        ]
      }
    },
    {
      "key": "not-evaluable",
      "label": "要求 E3 / 需要独立复跑",
      "outcome": "NOT EVALUABLE",
      "requirement": {
        "claim_id": "EXPLORER-NE",
        "claim": "LAB-20261219-0001 may be used as E3 independent evidence for this internal review",
        "required_evidence_level": "E3",
        "require_independent": true,
        "as_of": "2026-12-20",
        "valid_until": "2026-12-31",
        "scope": {
          "subject": {
            "project_id": "SynomosAI/open-review-bench"
          }
        }
      },
      "result": {
        "schema": "lgd-lab-claim-outcome/0.1",
        "claim_id": "EXPLORER-NE",
        "claim": "LAB-20261219-0001 may be used as E3 independent evidence for this internal review",
        "receipt_id": "LAB-20261219-0001",
        "outcome": "NOT EVALUABLE",
        "first_blocking_gate": "evidence_level",
        "gates": [
          {
            "name": "receipt_integrity",
            "status": "PASS",
            "detail": "payload_sha256 and Ed25519 signature verify; authorship is not truth"
          },
          {
            "name": "scope_match",
            "status": "PASS",
            "detail": "all declared scope fields match the receipt"
          },
          {
            "name": "evidence_level",
            "status": "NOT_EVALUATED",
            "detail": "receipt has E2, requirement is E3; absence of evidence is not a pass"
          },
          {
            "name": "independence",
            "status": "NOT_EVALUATED",
            "detail": "not reached: blocked by evidence_level"
          },
          {
            "name": "freshness",
            "status": "NOT_EVALUATED",
            "detail": "not reached: blocked by evidence_level"
          }
        ],
        "next_action": "submit evidence at the required level (E3+ requires an independent rerun), then evaluate this claim again",
        "not_claimed": [
          "a check outcome is not an authorisation or a release decision",
          "this does not prove the claim beyond the gates named here",
          "a valid signature proves authorship of this digest only; it is not truth or authority",
          "not a certification, accreditation or independent third-party review"
        ]
      }
    },
    {
      "key": "stale",
      "label": "同一要求，但 as_of 已过 valid_until",
      "outcome": "STALE",
      "requirement": {
        "claim_id": "EXPLORER-STALE",
        "claim": "LAB-20261219-0001 may be used as E2 evidence after its declared validity window",
        "required_evidence_level": "E2",
        "require_independent": false,
        "as_of": "2027-01-02",
        "valid_until": "2026-12-31",
        "scope": {
          "subject": {
            "project_id": "SynomosAI/open-review-bench"
          }
        }
      },
      "result": {
        "schema": "lgd-lab-claim-outcome/0.1",
        "claim_id": "EXPLORER-STALE",
        "claim": "LAB-20261219-0001 may be used as E2 evidence after its declared validity window",
        "receipt_id": "LAB-20261219-0001",
        "outcome": "STALE",
        "first_blocking_gate": "freshness",
        "gates": [
          {
            "name": "receipt_integrity",
            "status": "PASS",
            "detail": "payload_sha256 and Ed25519 signature verify; authorship is not truth"
          },
          {
            "name": "scope_match",
            "status": "PASS",
            "detail": "all declared scope fields match the receipt"
          },
          {
            "name": "evidence_level",
            "status": "PASS",
            "detail": "receipt has E2, requirement is E2"
          },
          {
            "name": "independence",
            "status": "PASS",
            "detail": "independent reproduction was not required for this claim"
          },
          {
            "name": "freshness",
            "status": "FAIL",
            "detail": "as_of 2027-01-02 is after valid_until 2026-12-31"
          }
        ],
        "next_action": "re-evaluate with an as_of inside the declared validity window, or issue a fresh requirement; do not present an expired result as ALLOW",
        "not_claimed": [
          "a check outcome is not an authorisation or a release decision",
          "this does not prove the claim beyond the gates named here",
          "a valid signature proves authorship of this digest only; it is not truth or authority",
          "not a certification, accreditation or independent third-party review"
        ]
      }
    },
    {
      "key": "refuse",
      "label": "receipt 的 claim 文本被改过",
      "outcome": "REFUSE",
      "requirement": {
        "claim_id": "EXPLORER-REFUSE",
        "claim": "tampered receipt claim",
        "required_evidence_level": "E2",
        "require_independent": false,
        "as_of": "2026-12-20",
        "valid_until": "2026-12-31",
        "scope": {
          "subject": {
            "project_id": "SynomosAI/open-review-bench"
          }
        }
      },
      "result": {
        "schema": "lgd-lab-claim-outcome/0.1",
        "claim_id": "EXPLORER-REFUSE",
        "claim": "tampered receipt claim",
        "receipt_id": "LAB-20261219-0001",
        "outcome": "REFUSE",
        "first_blocking_gate": "receipt_integrity",
        "gates": [
          {
            "name": "receipt_integrity",
            "status": "FAIL",
            "detail": "integrity: payload_sha256 mismatch (body changed or digest stale); integrity: Ed25519 signature verification failed for key_id 'lab-demo-20261220'"
          },
          {
            "name": "scope_match",
            "status": "NOT_EVALUATED",
            "detail": "not reached: blocked by receipt_integrity"
          },
          {
            "name": "evidence_level",
            "status": "NOT_EVALUATED",
            "detail": "not reached: blocked by receipt_integrity"
          },
          {
            "name": "independence",
            "status": "NOT_EVALUATED",
            "detail": "not reached: blocked by receipt_integrity"
          },
          {
            "name": "freshness",
            "status": "NOT_EVALUATED",
            "detail": "not reached: blocked by receipt_integrity"
          }
        ],
        "next_action": "provide an intact, correctly signed receipt; a changed body or an invalid signature is not repaired by argument",
        "not_claimed": [
          "a check outcome is not an authorisation or a release decision",
          "this does not prove the claim beyond the gates named here",
          "a valid signature proves authorship of this digest only; it is not truth or authority",
          "not a certification, accreditation or independent third-party review"
        ]
      }
    }
  ]
};

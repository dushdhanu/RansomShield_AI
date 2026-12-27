from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import AssessmentType, Question, RiskCategory

DEFAULT_QUESTIONS: list[dict[str, object]] = [
    # --- Organisation assessment questions (18 total: 3 per category) ---
    {
        "category": RiskCategory.BACKUP.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 1,
        "prompt": "Are offline or immutable backups maintained separately from the production network?",
        "help_text": "Follow the 3-2-1 backup strategy with at least one air-gapped or immutable copy.",
    },
    {
        "category": RiskCategory.BACKUP.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 2,
        "prompt": "Are backup restoration drills tested on a regular schedule (at least quarterly)?",
        "help_text": "Untested backups frequently fail during real ransomware recovery.",
    },
    {
        "category": RiskCategory.BACKUP.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 3,
        "prompt": "Are backup management consoles protected with dedicated credentials and MFA?",
        "help_text": "Ransomware operators actively target backup consoles to delete recovery points.",
    },
    {
        "category": RiskCategory.ACCESS_MFA.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 4,
        "prompt": "Is Multi-Factor Authentication (MFA) enforced for all remote access, VPN, and email accounts?",
        "help_text": "Phishing-resistant MFA significantly reduces credential-based initial access.",
    },
    {
        "category": RiskCategory.ACCESS_MFA.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 5,
        "prompt": "Are administrative privileges restricted using least-privilege and separate admin accounts?",
        "help_text": "Daily-use employee accounts should never hold domain or local administrator rights.",
    },
    {
        "category": RiskCategory.ACCESS_MFA.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 6,
        "prompt": "Are dormant accounts and departed employee credentials revoked promptly?",
        "help_text": "Deactivate accounts immediately upon offboarding to prevent unauthorized reuse.",
    },
    {
        "category": RiskCategory.PATCHING.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 7,
        "prompt": "Are critical security patches applied to internet-facing systems within 7–14 days?",
        "help_text": "Unpatched VPN appliances, firewalls, and web servers are common ransomware entry points.",
    },
    {
        "category": RiskCategory.PATCHING.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 8,
        "prompt": "Are operating systems and third-party software kept within vendor support (no end-of-life systems)?",
        "help_text": "Unsupported software no longer receives security fixes.",
    },
    {
        "category": RiskCategory.PATCHING.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 9,
        "prompt": "Is an up-to-date asset inventory maintained to track patch coverage across all devices?",
        "help_text": "You cannot patch servers or workstations that are missing from your inventory.",
    },
    {
        "category": RiskCategory.ENDPOINT.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 10,
        "prompt": "Is centrally managed endpoint protection or EDR deployed across all workstations and servers?",
        "help_text": "Central alerting helps detect suspicious encryption or lateral movement early.",
    },
    {
        "category": RiskCategory.ENDPOINT.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 11,
        "prompt": "Are Office macros from the internet and unauthorized script execution restricted on endpoints?",
        "help_text": "Blocking untrusted macros and PowerShell abuse stops common phishing payloads.",
    },
    {
        "category": RiskCategory.ENDPOINT.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 12,
        "prompt": "Is network segmentation used to isolate critical servers from general user workstations?",
        "help_text": "Segmentation limits ransomware blast radius if a single endpoint is compromised.",
    },
    {
        "category": RiskCategory.INCIDENT_RESPONSE.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 13,
        "prompt": "Does the organisation maintain a documented ransomware incident response and isolation playbook?",
        "help_text": "Keep an offline/printed copy accessible even if internal systems are encrypted.",
    },
    {
        "category": RiskCategory.INCIDENT_RESPONSE.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 14,
        "prompt": "Are incident response roles, escalation contacts, and external reporting channels clearly defined?",
        "help_text": "Clear ownership prevents delays during the first critical hour of an attack.",
    },
    {
        "category": RiskCategory.INCIDENT_RESPONSE.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 15,
        "prompt": "Has the team conducted a ransomware tabletop exercise within the last 12 months?",
        "help_text": "Regular exercises expose gaps in containment, communication, and recovery.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 16,
        "prompt": "Do all employees receive onboarding and annual phishing/ransomware awareness training?",
        "help_text": "Staff awareness lowers the likelihood of malicious attachment execution.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 17,
        "prompt": "Is there a simple, well-known channel for staff to report suspicious emails or ransom notes?",
        "help_text": "Fast reporting enables IT to isolate affected machines before spread.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.ORGANISATION.value,
        "order_index": 18,
        "prompt": "Are staff trained to verify urgent payment or credential requests through a second channel?",
        "help_text": "Out-of-band verification defeats social engineering and impersonation attacks.",
    },
    # --- Employee awareness questions (6 total) ---
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.AWARENESS.value,
        "order_index": 1,
        "prompt": "Scenario: You receive an unexpected invoice ZIP attachment from an unknown sender urging immediate opening. Safe action: Report it to IT/security and do not open the attachment.",
        "help_text": "Select 'correct' if you would report without opening, or 'wrong' if you would open it first.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.AWARENESS.value,
        "order_index": 2,
        "prompt": "Scenario: A pop-up claims your files are encrypted and demands payment within 24 hours. Safe action: Disconnect from the network immediately and notify IT/security without paying.",
        "help_text": "Rapid network isolation stops ransomware from encrypting shared network drives.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.AWARENESS.value,
        "order_index": 3,
        "prompt": "Scenario: An email asks you to click a link and re-enter your work password plus MFA code to avoid account suspension. Safe action: Do not click; verify directly via the official portal or IT.",
        "help_text": "Legitimate IT teams never ask for your password or MFA code via email.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.AWARENESS.value,
        "order_index": 4,
        "prompt": "Scenario: You find an unlabelled USB flash drive in the office lobby. Safe action: Hand it over to IT/security instead of plugging it into your workstation.",
        "help_text": "Unknown removable media can deliver malware automatically upon connection.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.AWARENESS.value,
        "order_index": 5,
        "prompt": "Scenario: A downloaded document asks you to click 'Enable Content' / 'Enable Macros' to view the text. Safe action: Keep macros disabled and verify the file with the sender.",
        "help_text": "Malicious Office macros are a primary ransomware delivery mechanism.",
    },
    {
        "category": RiskCategory.AWARENESS.value,
        "question_type": AssessmentType.AWARENESS.value,
        "order_index": 6,
        "prompt": "Scenario: You reuse the same password for your personal accounts and your work VPN. Safe action: Use a unique, strong password for work accounts with MFA enabled.",
        "help_text": "Credential stuffing from external breaches often leads to corporate network compromise.",
    },
]


def seed_default_questions(db: Session) -> dict[str, int]:
    existing_pairs = set(
        db.execute(select(Question.question_type, Question.prompt)).all()
    )
    inserted = 0

    for item in DEFAULT_QUESTIONS:
        key = (str(item["question_type"]), str(item["prompt"]))
        if key in existing_pairs:
            continue
        db.add(
            Question(
                category=str(item["category"]),
                question_type=str(item["question_type"]),
                order_index=int(item["order_index"]),
                prompt=str(item["prompt"]),
                help_text=str(item["help_text"]) if item.get("help_text") else None,
                is_active=True,
            )
        )
        inserted += 1

    if inserted:
        db.commit()

    total = db.query(Question).count()
    return {"inserted": inserted, "total": total}


if __name__ == "__main__":
    with SessionLocal() as session:
        result = seed_default_questions(session)
        print(
            f"Question seed complete: inserted={result['inserted']}, total={result['total']}"
        )

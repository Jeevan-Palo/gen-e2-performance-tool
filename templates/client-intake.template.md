# Performance Testing – Optional Client Intake Starter

> **Note:** You do **not** have to use this form—share any PDF, Word doc, meeting transcript, email, or notes you already have.
> If you don't know exact technical numbers (like VUs, response time SLAs, ramp durations, or traffic splits), leave them blank—we will propose sensible defaults for your review and approval.

## 1. Project & Key Contacts
- **Client / Business Unit:**
- **Application Name:**
- **Business Owner (approves scope & sign-off):**
- **Environment Owner (authorises testing):**
- **Operations / Support Contact (agrees stop/abort rules):**

## 2. Why Are We Testing Now?
*(Example: "Upcoming promotional sale in December; need baseline & peak capacity check before launch.")*
- **Goal / Trigger:**
- **Target Date / Release Milestone:**

## 3. Important User Journeys (3–6 flows)
*(Example: "1) Home -> Browse catalog -> Search -> Product detail -> Cart/Checkout")*

| Priority | Journey / Feature | What Happens in Plain English | Notes / Constraints |
|---|---|---|---|
| High | | | |
| High | | | |
| Medium | | | |

- **Out of Scope (do NOT test or touch):**

## 4. Rough Traffic & Timing (Fill only what you know)
- **Peak Users or Orders/Hour:** *(Example: "~150 concurrent users or ~400 orders/hour", or "Unknown — please advise")*
- **Busiest Days / Hours:** *(Example: "Weekdays 9 AM–1 PM SGT")*
- **Expected Growth:** *(Example: "+25% over next 6 months", or "Unknown")*

## 5. Expectations & Test Types Needed
- **Target Speed / SLA (if any):** *(Example: "Pages under 2 seconds normally", or "None defined yet")*
- **Test Types of Interest:**
  - `[ ]` **Load Test** (expected normal/peak traffic)
  - `[ ]` **Stress Test** (find where performance degrades or breaks)
  - `[ ]` **Spike Test** (sudden burst of traffic and recovery)
  - `[ ]` **Endurance / Soak Test** (sustained run over hours for memory leaks/drift)

## 6. Target Environment & Guardrails
- **Target URL(s):**
- **Environment Type:** `[ ] Dedicated/Private Test`  `[ ] Shared/Staging`  `[ ] Production/Public (strict guardrails)`
- **Allowed Test Window:**
- **External Dependencies (payment/SMS/email):** *(Example: "Payment gateway mocked in test environment")*
- **Monitoring Available:** *(Example: "APM + DB CPU/memory", or "None / load-generator metrics only")*

## 7. Test Data & Safety
- **Test Accounts Available?** *(Yes / No — never paste passwords in intake docs)*
- **Cleanup Needed After Tests?**
- **Safety Check:** `[ ] Only non-production / synthetic / masked test data will be used.`

## 8. Questions or Risks to Flag
-

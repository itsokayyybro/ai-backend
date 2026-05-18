# TechEnd n8n Workflows

## Prerequisites
- n8n instance running (local or hosted)
- TechEnd AI Backend deployed and accessible

## Workflows

### 1. Agent on Demand
**File:** `Agent_on_Demand.json`

Trigger an AI agent via HTTP webhook and receive results.

**Import Steps:**
1. Open n8n → New Workflow → Import from file
2. Select `Agent_on_Demand.json`
3. Update these values:
   - Login node URL → your TechEnd API URL
   - Login credentials → your API email/password
   - Run AI Agent URL → your TechEnd API URL

**Usage:**
POST to your webhook URL:
```json
{
  "task": "Your task here",
  "tools": ["web_search", "calculator"],
  "max_iterations": 5
}
```

**Branches:**
- Success → returns agent result to caller
- Failure → posts error notification to configured endpoint

---

### 2. Document Q&A
**File:** `Document_QA.json`

Query your uploaded documents via webhook.

**Usage:**
POST to your webhook URL:
```json
{
  "question": "Your question here"
}
```

---

### 3. Scheduled Daily Report
**File:** `Scheduled_Report.json`

Automatically generates AI report on schedule.

**Configuration:**
- Set schedule time in Schedule Trigger node
- Update report topic in Generate Report node
- Update notification URL in Send Report node

## Support
Contact TechEnd for integration support.
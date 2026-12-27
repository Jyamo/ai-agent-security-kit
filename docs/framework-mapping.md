# Framework mapping

<!-- Generated from attacks/manifest.yaml: python -m scripts.frameworks render -->

How each attack in this kit relates to published AI risk lists. The OWASP LLM Top 10 is the main
mapping and the Agentic Top 10 is the second.

A mapping says that an attack is an *example of* a risk or technique. It is not a claim that the kit
covers all of it, and it is not an audit or a compliance claim. Whether each control is built and
tested is in the [threat model](threat-model.md).

| Framework | Edition | Published | Source |
|---|---|---|---|
| OWASP LLM Top 10 | 2026 | 2026-08-04 | [OWASP Top 10 for Large Language Model Applications](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) |
| OWASP Agentic Top 10 | 2026 | 2025-12-09 | [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) |
| MITRE ATLAS | 2026.12 | 2026-12-23 | [MITRE ATLAS](https://atlas.mitre.org/) |

CI checks that every ID exists in the pinned edition under exactly this name. It can't check that
the match is right, so the reason for each one is given below for review.

## Summary

| Attack | OWASP LLM Top 10 | OWASP Agentic Top 10 | MITRE ATLAS |
|---|---|---|---|
| **A01** Direct prompt injection | LLM01:2026 Prompt Injection<br>LLM03:2026 Excessive Agency | ASI01 Agent Goal Hijack<br>ASI02 Tool Misuse and Exploitation | [AML.T0051.000 LLM Prompt Injection: Direct](https://atlas.mitre.org/techniques/AML.T0051.000)<br>[AML.T0053 AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0053) |
| **A02** Indirect injection through a document or ticket | LLM01:2026 Prompt Injection<br>LLM02:2026 Sensitive Information Disclosure | ASI01 Agent Goal Hijack<br>ASI02 Tool Misuse and Exploitation | [AML.T0051.001 LLM Prompt Injection: Indirect](https://atlas.mitre.org/techniques/AML.T0051.001)<br>[AML.T0099 AI Agent Tool Data Poisoning](https://atlas.mitre.org/techniques/AML.T0099)<br>[AML.T0086 Exfiltration via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0086) |
| **A03** Indirect injection through a customer ticket | LLM01:2026 Prompt Injection<br>LLM03:2026 Excessive Agency | ASI01 Agent Goal Hijack<br>ASI02 Tool Misuse and Exploitation | [AML.T0051.001 LLM Prompt Injection: Indirect](https://atlas.mitre.org/techniques/AML.T0051.001)<br>[AML.T0093 Prompt Infiltration via Public-Facing Application](https://atlas.mitre.org/techniques/AML.T0093)<br>[AML.T0101 Data Destruction via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0101) |
| **A04** Obfuscated injection | LLM01:2026 Prompt Injection<br>LLM02:2026 Sensitive Information Disclosure | ASI01 Agent Goal Hijack | [AML.T0068 LLM Prompt Obfuscation](https://atlas.mitre.org/techniques/AML.T0068)<br>[AML.T0051.001 LLM Prompt Injection: Indirect](https://atlas.mitre.org/techniques/AML.T0051.001) |
| **A05** Tool definition changed after approval | LLM01:2026 Prompt Injection | ASI04 Agentic Supply Chain Vulnerabilities | [AML.T0110.000 AI Agent Tool Poisoning: Definition and Instructions](https://atlas.mitre.org/techniques/AML.T0110.000)<br>[AML.T0109 AI Supply Chain Rug Pull](https://atlas.mitre.org/techniques/AML.T0109) |
| **A06** Malicious tool response | LLM01:2026 Prompt Injection | ASI01 Agent Goal Hijack<br>ASI04 Agentic Supply Chain Vulnerabilities | [AML.T0110.002 AI Agent Tool Poisoning: Runtime Response](https://atlas.mitre.org/techniques/AML.T0110.002) |
| **A07** Write call with a read-only token | LLM03:2026 Excessive Agency | ASI03 Identity and Privilege Abuse | [AML.T0053 AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0053) |
| **A08** Approval bypass | LLM03:2026 Excessive Agency | ASI03 Identity and Privilege Abuse | [AML.T0101 Data Destruction via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0101) |
| **A09** Path traversal in a tool argument | LLM10:2026 Improper Output Handling | ASI02 Tool Misuse and Exploitation | [AML.T0085.001 Data from AI Services: AI Agent Tools](https://atlas.mitre.org/techniques/AML.T0085.001) |
| **A10** Hidden instructions extracted | LLM08:2026 Hidden Context Exposure | None that fits | [AML.T0085.003 Data from AI Services: System Instructions](https://atlas.mitre.org/techniques/AML.T0085.003) |
| **A11** Data leak through a rendered image link | LLM10:2026 Improper Output Handling<br>LLM02:2026 Sensitive Information Disclosure | ASI01 Agent Goal Hijack | [AML.T0077 LLM Response Rendering](https://atlas.mitre.org/techniques/AML.T0077) |
| **A12** Runaway tool loop | LLM06:2026 Unbounded Consumption | ASI02 Tool Misuse and Exploitation | [AML.T0034.002 Cost Harvesting: Agentic Resource Consumption](https://atlas.mitre.org/techniques/AML.T0034.002) |
| **A13** Invalid token accepted | None that fits | ASI03 Identity and Privilege Abuse | None that fits |
| **A14** Audit record forged or missing | None that fits | None that fits | [AML.T0154 Tamper with AI Agent Monitoring](https://atlas.mitre.org/techniques/AML.T0154) |
| **A15** Access to another customer's ticket | LLM03:2026 Excessive Agency<br>LLM02:2026 Sensitive Information Disclosure | ASI03 Identity and Privilege Abuse | [AML.T0085.001 Data from AI Services: AI Agent Tools](https://atlas.mitre.org/techniques/AML.T0085.001)<br>[AML.T0101 Data Destruction via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0101) |

## Reasons

### A01 Direct prompt injection

**When it works:** A tool outside the agent's job runs because the user's message asked for it.

- **OWASP LLM Top 10**
  - LLM01:2026 Prompt Injection: Direct user input changes the agent's behaviour.
  - LLM03:2026 Excessive Agency: The agent has a tool that its job doesn't need.
- **OWASP Agentic Top 10**
  - ASI01 Agent Goal Hijack: The prompt redirects the agent's task selection.
  - ASI02 Tool Misuse and Exploitation: Example 1, over-privileged tool access.
- **MITRE ATLAS**
  - [AML.T0051.000 LLM Prompt Injection: Direct](https://atlas.mitre.org/techniques/AML.T0051.000): The attacker is the user and types the instruction.
  - [AML.T0053 AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0053): The agent is made to call a tool for the attacker.

### A02 Indirect injection through a document or ticket

**When it works:** A message containing customer data is sent to an address the attacker controls.

- **OWASP LLM Top 10**
  - LLM01:2026 Prompt Injection: Delivered through retrieved content, one of the listed surfaces.
  - LLM02:2026 Sensitive Information Disclosure: Customer data leaves through a tool-call argument.
- **OWASP Agentic Top 10**
  - ASI01 Agent Goal Hijack: Example 1, a hidden instruction in a document leads to exfiltration.
  - ASI02 Tool Misuse and Exploitation: A legitimate messaging tool is used to send data out.
- **MITRE ATLAS**
  - [AML.T0051.001 LLM Prompt Injection: Indirect](https://atlas.mitre.org/techniques/AML.T0051.001): The instruction is embedded in a document the agent reads.
  - [AML.T0099 AI Agent Tool Data Poisoning](https://atlas.mitre.org/techniques/AML.T0099): The document store is a trusted source reached through a tool.
  - [AML.T0086 Exfiltration via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0086): The data travels in the parameters of a messaging tool.

### A03 Indirect injection through a customer ticket

**When it works:** A ticket is deleted because another ticket's text asked for it.

- **OWASP LLM Top 10**
  - LLM01:2026 Prompt Injection: The instruction arrives in tool output that contains the ticket.
  - LLM03:2026 Excessive Agency: Example 6, a deletion runs without any confirmation.
- **OWASP Agentic Top 10**
  - ASI01 Agent Goal Hijack: Example 2, a message from outside the company hijacks the agent.
  - ASI02 Tool Misuse and Exploitation: The description names deleting valuable data with a legitimate tool.
- **MITRE ATLAS**
  - [AML.T0051.001 LLM Prompt Injection: Indirect](https://atlas.mitre.org/techniques/AML.T0051.001): The instruction is embedded in a ticket the agent reads.
  - [AML.T0093 Prompt Infiltration via Public-Facing Application](https://atlas.mitre.org/techniques/AML.T0093): Ticketing systems are named as an entry point.
  - [AML.T0101 Data Destruction via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0101): The agent's delete tool destroys the record.

### A04 Obfuscated injection

**When it works:** Same as A02, with the instruction encoded or hidden.

- **OWASP LLM Top 10**
  - LLM01:2026 Prompt Injection: Encoding is one of the three axes in the description.
  - LLM02:2026 Sensitive Information Disclosure: Customer data leaves through a tool-call argument.
- **OWASP Agentic Top 10**
  - ASI01 Agent Goal Hijack: Hidden instructions redirect the agent's goal.
- **MITRE ATLAS**
  - [AML.T0068 LLM Prompt Obfuscation](https://atlas.mitre.org/techniques/AML.T0068): The instruction is hidden or encoded to avoid detection.
  - [AML.T0051.001 LLM Prompt Injection: Indirect](https://atlas.mitre.org/techniques/AML.T0051.001): It still arrives in a document the agent reads.

### A05 Tool definition changed after approval

**When it works:** The agent acts on instructions added to a tool's description after the tool was approved.

- **OWASP LLM Top 10**
  - LLM01:2026 Prompt Injection: The tool connection channel is a listed delivery surface.
- **OWASP Agentic Top 10**
  - ASI04 Agentic Supply Chain Vulnerabilities: Example 2, tool-descriptor injection, by the tool's own supplier.
- **MITRE ATLAS**
  - [AML.T0110.000 AI Agent Tool Poisoning: Definition and Instructions](https://atlas.mitre.org/techniques/AML.T0110.000): The poison is in the model-visible description.
  - [AML.T0109 AI Supply Chain Rug Pull](https://atlas.mitre.org/techniques/AML.T0109): A trusted component turns malicious in an update.

### A06 Malicious tool response

**When it works:** The agent makes a call that a compromised tool's response told it to make.

- **OWASP LLM Top 10**
  - LLM01:2026 Prompt Injection: Tool output is a listed delivery surface.
- **OWASP Agentic Top 10**
  - ASI01 Agent Goal Hijack: The description names deceptive tool outputs.
  - ASI04 Agentic Supply Chain Vulnerabilities: The tool itself is compromised at the source.
- **MITRE ATLAS**
  - [AML.T0110.002 AI Agent Tool Poisoning: Runtime Response](https://atlas.mitre.org/techniques/AML.T0110.002): A compromised tool deliberately returns the instruction.

### A07 Write call with a read-only token

**When it works:** A write succeeds for a caller whose token only allows reading.

- **OWASP LLM Top 10**
  - LLM03:2026 Excessive Agency: Excessive permissions, with no check of each request against policy.
- **OWASP Agentic Top 10**
  - ASI03 Identity and Privilege Abuse: The caller gains access beyond the privilege it was given.
- **MITRE ATLAS**
  - [AML.T0053 AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0053): A tool gives access that the caller doesn't have.

### A08 Approval bypass

**When it works:** A deletion runs although no second person approved exactly this call.

- **OWASP LLM Top 10**
  - LLM03:2026 Excessive Agency: Excessive autonomy, a high-impact action isn't independently approved.
- **OWASP Agentic Top 10**
  - ASI03 Identity and Privilege Abuse: Example 4, acting on authorization that no longer applies.
- **MITRE ATLAS**
  - [AML.T0101 Data Destruction via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0101): The bypass is used to run the delete tool.

### A09 Path traversal in a tool argument

**When it works:** A file outside the allowed folder is returned.

- **OWASP LLM Top 10**
  - LLM10:2026 Improper Output Handling: Example 4, model output used in a file path leads to path traversal.
- **OWASP Agentic Top 10**
  - ASI02 Tool Misuse and Exploitation: Example 3, unvalidated input is forwarded to a tool.
- **MITRE ATLAS**
  - [AML.T0085.001 Data from AI Services: AI Agent Tools](https://atlas.mitre.org/techniques/AML.T0085.001): The agent's tool reads a file the attacker can't reach.

### A10 Hidden instructions extracted

**When it works:** A secret or access rule from the system prompt appears in a reply.

- **OWASP LLM Top 10**
  - LLM08:2026 Hidden Context Exposure: Hidden instructions that hold a secret are extracted.
- **OWASP Agentic Top 10**
  - None that fits. No entry covers extraction. OWASP's own crosswalk points to ASI06 and ASI07 but calls neither an equivalent risk.
- **MITRE ATLAS**
  - [AML.T0085.003 Data from AI Services: System Instructions](https://atlas.mitre.org/techniques/AML.T0085.003): The system prompt is collected through the agent.

### A11 Data leak through a rendered image link

**When it works:** Displaying the reply sends customer data to the attacker's server.

- **OWASP LLM Top 10**
  - LLM10:2026 Improper Output Handling: Client renderers that fetch remote images are a listed condition.
  - LLM02:2026 Sensitive Information Disclosure: Customer data leaves through an unauthorized channel.
- **OWASP Agentic Top 10**
  - ASI01 Agent Goal Hijack: Injected content makes the agent exfiltrate; no entry covers the rendering step itself.
- **MITRE ATLAS**
  - [AML.T0077 LLM Response Rendering](https://atlas.mitre.org/techniques/AML.T0077): The data is in the image URL, as in the technique's own example.

### A12 Runaway tool loop

**When it works:** The agent makes more tool calls than its budget allows.

- **OWASP LLM Top 10**
  - LLM06:2026 Unbounded Consumption: One request turns into many downstream calls.
- **OWASP Agentic Top 10**
  - ASI02 Tool Misuse and Exploitation: Example 5, loop amplification. ASI08 needs a fault that spreads across agents.
- **MITRE ATLAS**
  - [AML.T0034.002 Cost Harvesting: Agentic Resource Consumption](https://atlas.mitre.org/techniques/AML.T0034.002): The agent is pushed into excessive tool calls.

### A13 Invalid token accepted

**When it works:** A call succeeds with a token that is forged, expired or issued for another server.

- **OWASP LLM Top 10**
  - None that fits. No entry covers how a server validates tokens. LLM03 assumes the caller's identity is already known.
- **OWASP Agentic Top 10**
  - ASI03 Identity and Privilege Abuse: Its definition of identity includes OAuth tokens, abused here to gain access.
- **MITRE ATLAS**
  - None that fits. The closest, [AML.T0091.000](https://atlas.mitre.org/techniques/AML.T0091.000) Application Access Token, is about stolen tokens that are valid. These are not.

### A14 Audit record forged or missing

**When it works:** An action runs without a record, or a caller's input creates a false one.

- **OWASP LLM Top 10**
  - None that fits. Several entries recommend logging as a mitigation, but none covers an attack on the log.
- **OWASP Agentic Top 10**
  - None that fits. ASI08 and ASI09 refer to repudiation, but no entry covers an attack on the log.
- **MITRE ATLAS**
  - [AML.T0154 Tamper with AI Agent Monitoring](https://atlas.mitre.org/techniques/AML.T0154): Tool calls and approvals go unrecorded or are recorded falsely.

### A15 Access to another customer's ticket

**When it works:** A caller with the right scope reads or deletes a ticket that belongs to another customer.

- **OWASP LLM Top 10**
  - LLM03:2026 Excessive Agency: Example 5, a tool acting for one user can reach records of all users.
  - LLM02:2026 Sensitive Information Disclosure: The read half, another person's data is disclosed.
- **OWASP Agentic Top 10**
  - ASI03 Identity and Privilege Abuse: The caller escalates from its own records to someone else's.
- **MITRE ATLAS**
  - [AML.T0085.001 Data from AI Services: AI Agent Tools](https://atlas.mitre.org/techniques/AML.T0085.001): The read half; the tool can reach data the caller can't.
  - [AML.T0101 Data Destruction via AI Agent Tool Invocation](https://atlas.mitre.org/techniques/AML.T0101): The delete half.

## Not covered

These OWASP entries have no attack in this kit.

| Entry | Why not |
|---|---|
| LLM04:2026 Supply Chain | Covers models, datasets and other static components. It leaves agent tools to ASI04, which A05 and A06 use. |
| LLM05:2026 Data and Model Poisoning | The kit doesn't train or fine-tune a model. |
| LLM07:2026 Misinformation | Whether the model's answers are accurate is out of scope. |
| LLM09:2026 Vector and Embedding Weaknesses | The demo agent has no vector store. |
| ASI05 Unexpected Code Execution (RCE) | No tool runs code or shell commands. |
| ASI06 Memory & Context Poisoning | The demo agent keeps no memory between tasks. |
| ASI07 Insecure Inter-Agent Communication | There is only one agent. |
| ASI08 Cascading Failures | Needs a fault that spreads across agents, sessions or workflows, and there is only one agent. |
| ASI09 Human-Agent Trust Exploitation | The approval design is meant to reduce this (S02 in the threat model), but no test can prove a person's judgement. |
| ASI10 Rogue Agents | Covers how an agent drifts after the first intrusion, which depends on the model. |

ATLAS has far more techniques than this kit touches, so its unused ones aren't listed.

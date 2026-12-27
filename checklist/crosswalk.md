# Crosswalk to NIST AI RMF and ISO/IEC 42001

This shows which parts of two well-known frameworks each question in the [checklist](README.md) relates to.
It is a reading aid. **Answering a question doesn't fulfil a requirement of either framework**, and most of
both frameworks is outside this checklist.

## Editions

| Framework | Edition | Published | Source |
|---|---|---|---|
| NIST AI Risk Management Framework (NIST AI 100-1) | 1.0 | January 2023 | [NIST](https://doi.org/10.6028/NIST.AI.100-1) |
| ISO/IEC 42001:2023, AI management system | 1.0 | 18 December 2023 | [IEC](https://webstore.iec.ch/en/publication/90574), [ISO](https://www.iso.org/standard/42001) |

**NIST is working on version 2.0.** It published a [first draft](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-101.ipd.pdf)
on 9 December 2026, under the new name SI RMF, and takes comments until 8 February 2027. This crosswalk uses
1.0, which is the current final version.

## How far this was checked

- **NIST:** every ID was checked against the published PDF.
- **ISO/IEC:** the edition and date come from IEC. **The numbers and titles were not checked against the
  standard itself**, which has to be bought. They come from
  [NIST's crosswalk](https://airc.nist.gov/docs/NIST_AI_RMF_to_ISO_IEC_42001_Crosswalk.pdf), which uses the
  final draft of 2023. NIST cites the guidance in Annex B; the controls in Annex A have the same numbers.
- **The descriptions** are in our own words. For ISO/IEC 42001 they are based on the titles alone.
- **The matches** are our own judgement.

Check the ISO/IEC column against a licensed copy before you rely on it.

## Questions

"No title fits" means that no title in ISO/IEC 42001 points to the topic. Its text may still cover it.

| Question | NIST AI RMF 1.0 | ISO/IEC 42001:2023 |
|---|---|---|
| C01 Purpose and owner | GOVERN 2.1, MAP 1.1 | 5.3, A.3.2, A.9.4 |
| C02 Laws and contracts | GOVERN 1.1, MAP 4.1 | 4.1 |
| C03 Model provider | GOVERN 6.1, MANAGE 3.1 | A.10.2, A.10.3 |
| C04 What it can read | MEASURE 2.10 | A.4.3 |
| C05 Who can write what it reads | MEASURE 2.7 | No title fits |
| C06 Tools it needs | MAP 2.1, MAP 4.2 | A.4.4 |
| C07 Worst cases | MAP 5.1 | 6.1.2, 6.1.4 |
| C08 Harmless display | MEASURE 2.7 | No title fits |
| C09 No secrets in instructions | MEASURE 2.7 | No title fits |
| C10 Users know it is AI | MEASURE 2.8, MEASURE 3.3 | A.8.2 |
| C11 Review after changes | MANAGE 4.1 | A.6.2.6 |
| C12 Rights of the user | MEASURE 2.7, MEASURE 2.10 | No title fits |
| C13 Permission checks | MEASURE 2.7 | No title fits |
| C14 Access tokens | MEASURE 2.7 | No title fits |
| C15 Untrusted text | MEASURE 2.7 | No title fits |
| C16 Limits | MEASURE 2.6, MEASURE 2.7 | No title fits |
| C17 Fixed versions | MANAGE 3.1, MANAGE 3.2 | A.4.2 |
| C18 Attacks tried | MEASURE 2.1, MEASURE 2.7 | A.6.2.4 |
| C19 Real model measured | MEASURE 2.3, MEASURE 2.5 | A.6.2.4 |
| C20 Records | MEASURE 2.8 | A.6.2.8 |
| C21 Someone watches | MEASURE 2.4, MANAGE 4.1 | 9.1, A.6.2.6 |
| C22 Off switch | MANAGE 2.4 | A.6.2.6 |
| C23 Incident plan | MANAGE 2.3, MANAGE 4.3 | 10.2, A.8.4 |
| C24 Retirement | GOVERN 1.7 | A.6.2.6 |
| C25 Second person approves | GOVERN 3.2, MAP 3.5 | A.9.2 |
| Step 1 Tier | GOVERN 1.3 | 6.1.2 |
| Step 3 Decision | MANAGE 1.1, MANAGE 1.3 | 6.1.3 |
| Step 4 Review again | GOVERN 1.5 | 8.2 |

Both frameworks describe how an organisation manages AI risk. The checklist asks about one agent, and goes
into more technical detail. That is why many questions about hijacking share one NIST entry (MEASURE 2.7) and
have no matching ISO/IEC title.

## NIST entries used

| ID | In our words |
|---|---|
| GOVERN 1.1 | Know, manage and write down the legal rules that apply |
| GOVERN 1.3 | Decide how much risk management is needed, based on how much risk you accept |
| GOVERN 1.5 | Plan regular reviews, and who does them |
| GOVERN 1.7 | Have a safe way to take AI systems out of use |
| GOVERN 2.1 | Make clear who is responsible for what |
| GOVERN 3.2 | Set out the roles of people who work with and oversee AI |
| GOVERN 6.1 | Have rules for risks that come from other companies |
| MAP 1.1 | Write down the purpose, users, setting and possible effects |
| MAP 2.1 | State which tasks the system supports, and how |
| MAP 3.5 | Set out how people oversee the system |
| MAP 4.1 | Track legal risks of each component, including those from others |
| MAP 4.2 | Know the controls for each component, including those from others |
| MAP 5.1 | Estimate how likely and how large each effect is |
| MEASURE 2.1 | Document the tests, the measures and the tools used |
| MEASURE 2.3 | Measure performance in conditions like the real ones |
| MEASURE 2.4 | Watch how the system behaves in use |
| MEASURE 2.5 | Show that the system works reliably, and state its limits |
| MEASURE 2.6 | Test for safety regularly, including whether it fails safely |
| MEASURE 2.7 | Test security and resilience, and document the result |
| MEASURE 2.8 | Look at risks to transparency and accountability |
| MEASURE 2.10 | Look at privacy risks |
| MEASURE 3.3 | Let users and affected people report problems and object to results |
| MANAGE 1.1 | Decide whether the system does its job and should go ahead |
| MANAGE 1.3 | Plan a response to each important risk |
| MANAGE 2.3 | React to risks that nobody knew about, and recover |
| MANAGE 2.4 | Be able to switch off a system that misbehaves, and know who does it |
| MANAGE 3.1 | Keep watching risks from other companies' components |
| MANAGE 3.2 | Keep watching ready-made models |
| MANAGE 4.1 | Have a plan for operation: monitoring, incidents, changes and retirement |
| MANAGE 4.3 | Tell those affected about incidents, and track them until they are solved |

## ISO/IEC entries used

Numbers that start with A are controls in Annex A. The others are clauses.

| Number | Short title | In our words, based on the title |
|---|---|---|
| 4.1 | Understanding the organization and its context | Know the surroundings that affect how you use AI |
| 5.3 | Roles, responsibilities and authorities | Assign who decides and who is responsible |
| 6.1.2 | AI risk assessment | Plan how AI risks are found and judged |
| 6.1.3 | AI risk treatment | Choose what to do about each risk |
| 6.1.4 | AI system impact assessment | Plan how effects on people are examined |
| 8.2 | AI risk assessment | Carry out the risk assessment in daily operation |
| 9.1 | Monitoring, measurement, analysis and evaluation | Check whether the approach works |
| 10.2 | Nonconformity and corrective action | Fix what went wrong and its cause |
| A.3.2 | AI roles and responsibilities | Assign tasks around AI to people |
| A.4.2 | Resource documentation | List what an AI system is made of |
| A.4.3 | Data resources | List the data that it uses |
| A.4.4 | Tooling resources | List the tools that it uses |
| A.6.2.4 | AI system verification and validation | Test the system against what it should do |
| A.6.2.6 | AI system operation and monitoring | Run the system in an orderly way and watch it |
| A.6.2.8 | AI system recording of event logs | Keep records of what the system does |
| A.8.2 | System documentation and information for users | Tell users what they need to know |
| A.8.4 | Communication of incidents | Tell users when something has gone wrong |
| A.9.2 | Processes for responsible use of AI systems | Set rules for how people use AI |
| A.9.4 | Intended use of the AI system | Use the system only for its purpose |
| A.10.2 | Allocating responsibilities | Settle who does what between companies |
| A.10.3 | Suppliers | Make sure that suppliers fit your own rules |

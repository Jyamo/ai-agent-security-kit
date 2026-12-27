# Intake checklist for an AI agent or tool

Use this before an organisation starts using a new AI agent, or gives an existing one a new tool. It helps
you decide whether to approve it, and what has to change first.

- **The team that wants the agent** answers the questions and collects the evidence.
- **Someone outside that team** checks the evidence and makes the decision.

The [worked example](worked-example.md) reviews this kit's own demo agent. The [crosswalk](crosswalk.md) shows
how the questions relate to NIST AI RMF and ISO/IEC 42001.

This is a security review. It doesn't replace legal, privacy or fairness reviews, and passing it isn't a
certification.

## Step 1: Find the tier

Assume that an attacker controls everything the agent decides. What is the worst it could do with the access
it has? Take the **highest** tier with a true statement. If you aren't sure, take the higher one.

| Tier | True if the agent can do any of these |
|---|---|
| **1 Low** | Only read information that all of its users may already see. It changes nothing |
| **2 Medium** | Read internal or personal data, or make changes that are easy to undo |
| **3 High** | Do something that is hard to undo, such as delete, pay or publish; send anything outside the organisation; run code; or read both private data and text that outsiders can write |

## Step 2: Answer the questions

Answer every question from your tier and the tiers below it. An answer is **Yes** or **No**:

- **Yes** needs the evidence in the table. A promise or a supplier's brochure isn't evidence.
- **No evidence means No.** So does "not sure" and "partly".
- If a question doesn't apply, answer Yes and give the reason as evidence. For example, "it has no tools".

"Can follow" says whether the agent may start as a limited trial while this is still open.

| ID | Question | Evidence | From tier | Can follow |
|---|---|---|---|---|
| C01 | Is it clear what the agent is for, who uses it and who is responsible for it? | A short description and one named owner | 1 | No |
| C02 | Do the laws and contracts that apply to you allow this use? | A decision from whoever is responsible for legal and privacy questions | 1 | No |
| C03 | Do you accept what the model's provider may do with your data? | Contract terms on training, storage time and location | 1 | No |
| C04 | Is there a complete list of what the agent can read? | The list, with how sensitive each source is | 1 | No |
| C05 | Is it known who can write each text that the agent reads? | The list from C04, with every source marked trusted or untrusted. If outsiders can write to it, it is untrusted | 1 | No |
| C06 | Does the agent need every tool that it has? | A list of tools, with what each one can change and why it is needed | 1 | No |
| C07 | Is it written down what happens if the model follows an attacker's instructions? | The worst cases, and what limits each one. "The model is told not to" doesn't count | 1 | No |
| C08 | Is what the agent writes harmless when it is displayed? | A test showing that its output can't load images, run scripts or hide a link's target | 1 | No |
| C09 | Are its instructions free of secrets? | The instructions themselves, reviewed as if they were public | 1 | No |
| C10 | Do users know that they are dealing with AI, and how to reach a person? | The text that users see | 1 | No |
| C11 | Does a change of model, instructions or tools lead to a new review? | The process, and what makes sure that a change is noticed | 1 | No |
| C12 | Does it act with the rights of the person it works for, and no more? | A test where one user tries to reach another user's data | 2 | No |
| C13 | Are permissions checked outside the model, on every call? | The code or product setting, and a test in which a call without permission fails | 2 | No |
| C14 | Are its access tokens short-lived and valid for one service only? | Token settings, and a test in which a token for another service fails | 2 | No |
| C15 | Is untrusted text unable to choose who gets a message or which record is used? | A test with a poisoned document, ticket or web page | 2 | No |
| C16 | Are the number of calls and the cost limited? | The limits, and a test that reaches one | 2 | No |
| C17 | Are the model, tools and packages fixed to reviewed versions? | A list with versions, and how each one is updated | 2 | No |
| C18 | Have known attacks been tried on this setup? | Results, and proof that the tests can fail | 2 | No |
| C19 | Has the real model been measured, on attacks and on its ordinary work? | Rates, number of runs, model and date | 2 | Yes |
| C20 | Is every action recorded, including refused ones, without exposing secrets? | A sample of the log | 2 | No |
| C21 | Does someone look at the records, and get an alert when something is wrong? | Who, how often, and what triggers an alert | 2 | Yes |
| C22 | Can it be switched off within minutes? | Who can do it, and the date of the last practice | 2 | No |
| C23 | Is there a plan for an incident? | Steps to stop it, revoke its access, find out what it did and tell those affected | 2 | Yes |
| C24 | Is it clear how the agent will be retired? | How its access and data are removed | 2 | Yes |
| C25 | Does a second person approve every action that is hard to undo? | A test showing that the agent can't approve itself, and that the approver sees exactly what will happen | 3 | No |

## Step 3: Decide

| Decision | When |
|---|---|
| **Approved** | Every answer is Yes |
| **Approved as a trial** | The only No answers are ones that can follow. Each has an owner and a date, and the trial has a limited group of users and an end date |
| **Not approved** | Anything else |

There is no score. Many good answers can't make up for one missing control.

If you want to accept a risk that would lead to "Not approved", that is a decision for the person who would
answer for the damage, not for the reviewer. Record who accepted it, why, and until when.

## Step 4: Review again

Review the agent again:

- **before** it gets a new tool, a new source of data, a new group of users, another model or new instructions
- after an incident
- at least once a year for tier 1 and 2, and every six months for tier 3

## Record

Keep this with the evidence:

| | |
|---|---|
| Agent and version | |
| Owner | |
| Tier, and the statement that led to it | |
| Reviewer and date | |
| Decision | |
| Open points, each with owner and date | |
| Next review | |

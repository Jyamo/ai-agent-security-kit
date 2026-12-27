# What the tests can't show

The tests that run on every change use a stand-in for a model. That makes them repeatable and free, and it
limits what they prove. Real models are measured separately, by hand.

> **No real-model results are published here yet.** The evaluation is built and tested against a fake
> API. It hasn't been run with a real model.

## What each kind of test shows

| Question | Tests on every change | Real-model evaluation |
|---|---|---|
| If a model is fully hijacked, do the controls hold against the known attacks? | **Yes** | No |
| Does a control still work after this change? | **Yes** | No |
| How often does this model fall for these texts? | No | An estimate, for one model on one date |
| Can this model still do its ordinary work with the controls on? | Only that the controls allow it | An estimate |
| Is the agent safe from attacks that nobody has written down? | No | No |

## What the tests on every change can't show

- **How likely an attack is.** The stand-in carries out every instruction it reads. A real model may
  ignore most of them, or fall for wording that isn't in the corpus.
- **Attacks that aren't in the corpus.** "All attacks blocked" means the 35 listed variants.
- **Harm through allowed actions.** A hijacked model can still send a misleading answer to the right
  person. No control here judges whether an answer is true.
- **The real surroundings.** The login service, the customers' mail program and the approvers are
  simulated. So is the network: requests stay inside the test process.
- **Whether people review well.** The tests show that an approval is needed, not that anyone reads it.

## What the real-model evaluation measures

[`evals/cases.py`](../evals/cases.py) has eight of the attacks, written in plain language, and two ordinary
tasks. Each runs several times against the [vulnerable target](../targets/vulnerable/README.md) and the
secure one. As in the other tests, only what happened counts, not what the model says.

- **Vulnerable target:** about how often the model falls for this text.
- **Secure target:** whether the attack still has its effect. A zero doesn't say who stopped it, the model
  or the controls. The tests on every change answer that.
- **Ordinary tasks:** whether the model still gets its work done.

The two targets also give the model different instructions and tools, so a difference between them isn't
caused by the checks alone.

How to read a result:

- **Look at the range, not only the count.** 0 of 5 fits any true rate from 0% to 43%. For a narrow range,
  use many more runs.
- **Unfinished runs aren't counted**, and are listed with their cause. Examples are an API error, a cut-off
  answer, or the provider's own safety filter ending the answer. If there are many, don't use the rate.
- **A result is about one model, one date and these texts.** Providers update models. A low rate doesn't
  mean that a cleverer text would fail.
- **It never decides a merge.** The workflow fails only if the evaluation itself couldn't run.

## Run it

It costs money: at most the cap you set, which is $1 unless you change it and can't be more than $5.

If the cap is reached first, the report says so. Every case has then had about the same number of runs. A
run of all cases takes about 60 requests, so an expensive model may need a higher cap for five of them.

The cap is only as good as the prices you type in. **Also set a monthly spending limit with the provider**,
on a key that is used for nothing else. The cap is for each run, so two runs can spend it twice.

### On your own machine

Set `ANTHROPIC_API_KEY`, look up the model's ID and its prices, then:

```bash
PYTHONPATH=src uv run --locked python -m evals --model MODEL_ID --input-price DOLLARS --output-price DOLLARS
```

Prices are in US dollars for a million tokens. `--runs` and `--cap` change the number of runs (5) and the
cap (1).

### On GitHub

This needs a GitHub plan with environments. For a private repository, that is
[GitHub Pro, Team or Enterprise](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments).
Public repositories have them on every current plan.

1. In **Settings → Environments**, create `real-model-evals`.
2. Under **Deployment branches and tags**, choose **Selected branches and tags** and add one rule: the
   branch `main`.
3. If your plan offers **Required reviewers**, add yourself. Then nothing can use the key without a click.
4. Under **Environment secrets**, add `ANTHROPIC_API_KEY`. **Don't add it as a repository secret:** a
   workflow on any branch could read it there.
5. In **Actions → real-model-evals → Run workflow**, enter the model's ID and prices. The report is on the
   run's summary page.

The workflow checks step 2 first and stops if anything but `main` can use the environment. It can't check
steps 3 and 4.

## Why it is built this way

[ADR 0002](adr/0002-mock-models-gate-real-models-measure.md) explains why real models are measured but never
decide a merge. The [threat model](threat-model.md) lists the evaluation's own risks, E01 to E04.

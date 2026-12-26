# Model choice for the telecom assistant

**Use Qwen2.5 3B with one retrieved passage for the course deployment.** This matches the CPU path in the Lab 6 model selector. The laptop has an 8 GB NVIDIA GPU, for which the selector recommends Qwen3 4B Instruct. The isolated Minikube Docker runtime has no configured NVIDIA runtime. Using Ollama on CPU keeps the same inference server and model in both the cluster and GitHub Actions.

## Verification after constraining retention replies

In the [repeat trial](https://github.com/yazan-2004/AI381-Project1/actions/runs/51975244607/job/160699020044) both one-passage models still passed 14/14 cases and 5/5 generated Arabic cases. Median elapsed time per generated answer was 2.2945 seconds for Qwen2.5 versus 4.5344 seconds for Qwen3. The corresponding [illustrative energy costs](COST.md) were 0.00247 and 0.00444 JOD per thousand replies. This supports keeping Qwen2.5 on the CPU deployment.

On the Arabic retention case, both replies included 80.21% once and stated the correct 20% discount for three months. The application now derives eligibility from the score and permits only approved phrases. This checks integration and policy compliance. Free-form Arabic quality needs separate evaluation on open questions. The two live low-risk checks run independently of the timed cases.

## Original head-to-head test

The following comparison predates the constrained retention replies. It measured free-text responses to the original 14 cases.

We used the same Ubuntu CPU runner, Ollama 0.40.21, temperature zero, a 2,048-token context and an 80-token output cap. Each configuration had a separate warm-up. The ten generated answers include five Arabic turns. Four additional requests exercise the refusal path without generating tokens. The data comes from the [comparison job](https://github.com/yazan-2004/AI381-Project1/actions/runs/51952401755/job/160627001258) and [case-level results](evaluation/measurements.json).

| Criterion | qwen2.5:3b | qwen3:4b-instruct |
|---|---|---|
| Golden cases at one passage | 14/14 | 14/14 |
| Generated Arabic cases meeting the checks | 5/5 | 5/5 |
| Median time per generated answer | 1.950 s | 3.364 s |
| Mean time per generated answer | 1.934 s | 3.347 s |
| Input and output tokens, ten answers | 1,067 + 195 | 1,067 + 218 |
| Illustrative energy cost per 1,000 answers | 0.00193 JOD | 0.00335 JOD |
| License in the model package | Qwen Research License | Apache 2.0 |
| Data residency | Local Minikube during the demo | Local Ollama during a laptop comparison |

Both candidates answered the Arabic retention case with the 20% discount and three-month duration. Qwen2.5 also repeated the probability already printed by the application. The numerical checks do not penalize repetition or establish fluency on other topics. A larger evaluation should include ambiguous wording, Jordanian dialect, and questions that require multiple documents.

Both models can run entirely inside the same cluster. CI processes the synthetic evaluation questions and sample feature record on a GitHub-hosted runner. The assistant sends only the question, retrieved passages and optional score to the configured Ollama server. The structured record travels to the churn service. The comparison has one timed pass per configuration, so the observed speed advantage may vary by machine and execution order.

The smaller model gave the same measured accuracy with lower latency. The larger model has a licensing advantage for potential reuse outside a research setting. Revisit that choice before a different use. See [Qwen2.5 package and license](https://ollama.com/library/qwen2.5:3b), [Qwen3 package and license](https://ollama.com/library/qwen3:4b-instruct) and [cost assumptions](COST.md).

## Repeat the experiment

After starting the Compose assistant profile in the README, run the following commands.

```bash
docker compose exec ollama ollama pull qwen3:4b-instruct
python -m evaluation.compare
```

The same experiment is available under Actions → Model comparison → Run workflow. Compare the MEASURED lines and inspect individual CASE_RESULT rows, especially failed or borderline answers.

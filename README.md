# RLFinal

The [original notebook](<FinalRLcode_(1)%20(1).ipynb>) is preserved in its original form. GitHub attributes the [original upload on May 2, 2025](https://github.com/rajvizala/RLFinal/commit/a994ac00812e5e5b6e13185ad6f889d9849b2a72) to [@rajvizala](https://github.com/rajvizala). The upload establishes repository provenance. The available history does not establish the complete collaborator list or each person's role.

## Offline reproduction study

The original notebook uses FinRL and refers to a sentiment-enriched training CSV. The independent study in [reproduction/](reproduction/) will use original synthetic prices, news and cached sentiment scores. Its purpose is to test the reproducibility of an offline reinforcement-learning experiment, including baselines, transaction costs and held-out evaluation. Synthetic results will describe the fixture and experiment only. They provide no evidence of real-market performance and are not financial advice.

The study runs on CPU without live market data, brokerage access, private datasets or external model calls. It leaves the notebook and its credits intact. The public repository has no verified license for reusing the notebook, so the study does not copy its code, outputs or inputs.

See the [experiment protocol](reproduction/PROTOCOL.md) for split boundaries, baselines, fees and metric definitions.

## Environment smoke check

From the repository root with CPython 3.11 or newer:

```sh
python3 -I -B -m unittest discover -s reproduction/tests -t . -v
```

The smoke suite requires only the standard library. It checks the Python runtime, a deterministic calculation and a local file round trip. It needs no downloads, credentials or network access.

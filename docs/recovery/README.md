# One source, two decisions

An engineer reviewing a remote dependency must choose between waiting for repeated timeouts and failing fast. The [public passage HELD-002](../../noetic/evals/heldout_dataset.json) also describes how to restore traffic. A rule that only says when to stop calling can leave a recovered service idle.

## Try it without credentials

In a checkout with Python 3.10+ run `python -m pip install -e .` once. Use a new folder. The [exercise](../../demo/reuse.py) uses the real rule extractor, run cache, Markdown writer and framework stack. It never launches an agent. The full ingest pipeline can send source text and saved context to configured providers. This smaller exercise stays on disk.

1. Run `python -X utf8 demo/reuse.py start .noetic/trial`. Read `.noetic/trial/source.txt`, then `.noetic/trial/frameworks/circuit-breaker.md`. The draft's first mental move favors failing fast after the threshold. The recovery exception appears in the source and is missing in the rule.
2. Stop here. In the Markdown file append “After cool-down, probe before restoring traffic.” inside the rule, before its closing parenthesis. Keep the Markdown formatting. The check for the word “probe” is an exercise hint. You decide whether the correction is faithful.
3. Run `python -X utf8 demo/reuse.py resume .noetic/trial`. Compare the displayed rule with the original. Type `approve` only if satisfied. The completed extract and write steps come from the saved run. Only review happens now.
4. On a second task run `python -X utf8 demo/reuse.py reuse .noetic/trial`. Should the scheduler immediately send the full backlog after a cooldown? The saved rule calls for a probe first. This is a worked decision by the reader. The program retrieves the rule and makes no network calls. Editing approved content blocks reuse until reviewed again. This exercise handles one approval cycle per folder.

[Recorded stdout](session.cast) and [run state before and after](history.json) show an actual process boundary after a completed write, two cached steps and one file. The recording collects output per process. The coding assistant scripted the edit and approval in this disposable folder. There was no independent human participant. A crash between a write and its checkpoint could still duplicate a file. A partially written state file, concurrent writers and paid agents are outside this demo.

## Optional first-use study

Time setup separately from reading through the first useful decision. Count edits and rejected drafts. On the second task record time to find the rule and whether it changed your recommendation. Stop if the rule misleads you and record why. No telemetry is collected. If you choose to share feedback, use [issue 9](https://github.com/KaiwalPanchal/Noetic/issues/9) with elapsed times, correction count, reuse outcome and a sanitized failure description only. Omit names, paths, customer details, prompts and raw logs.

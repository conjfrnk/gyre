# The spiral fit on a Mac

Runs `fit_spiral.py` of `villa` on the graphics processor of a Mac, unchanged, and makes sure that the result is not garbage.

**The problem.** When the screen needs the graphics processor, macOS ends long pieces of other work. PyTorch prints `command buffer exited with error status` and goes on, with whatever is in memory. The fit then runs to its end and saves a result as if nothing had happened. In one fit of ours this happened at steps 3, 1,107 and 1,249, and only a line in the log told of it.

**What this does.**

- It runs the fit in legs of 250 steps. Every leg starts from the last sound save, which also holds the state of the optimizer and of all random numbers.
- It reads the log. A leg with that line in it is thrown away and done again.
- It ends the fitter after every leg. On a Mac the fitter loses about 15 MB of memory with every step, 12 GB after 820 steps.
- It limits what PyTorch may keep of the graphics memory. Without a limit one fit grew to 50 GB.
- A fit that was stopped goes on where it was, with the same command.

In a check of 40 steps, two legs of 20 differed from one piece by .10% of the spread of the flow field. Two runs in one piece differed by .01%.

## Use

In the Python environment of the fitter:

    python fit_on_a_mac.py villa/spiral-fitting \
        --dataset DATASET --cache CACHE --out RUN --settings settings.json

- `--dataset` and `--cache` are those of `fit_spiral.py`.
- `--settings` is a JSON file of the settings that differ from the fitter's own, for example `{"z_begin": 15168, "z_end": 15744, "optimizer_num_training_steps": 3000}`.
- `RUN` then holds `checkpoint_fitted.ckpt`, the whole log, and the steps that are done.
- Do not run two programs on the graphics processor at once. Then macOS cuts off work much more often, and legs are only repeated.

3,000 steps on 576 slices with the default samples take 64 to 90 minutes on an M1 Max with 64 GB of memory.

Tests, a quarter of a minute: `python -m unittest test_fit_on_a_mac`

Tried with `villa` of November 5, 2026. It changes one number of the running fitter, how often it saves (`AUTOSAVE_INTERVAL_ITERATIONS` in `fit_session.py`), because there is no setting for it.

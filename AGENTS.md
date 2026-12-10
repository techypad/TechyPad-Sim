# Simulator contributor rules

Read this file and `README.md` before editing. Check the branch and working tree first. Work on a task branch; propose a draft pull request and do not merge to `main` without the owner's decision. Never copy private app source, firmware, credentials, logs, user profiles, or absolute local paths into this public repository.

Keep the simulator standalone and dependency free unless the task needs otherwise. Run `python -m unittest discover -s tests -v` for protocol changes. Document verified behavior and limitations in `README.md`. Do not claim this model proves real hardware, certificates, flashing, or firmware installation.

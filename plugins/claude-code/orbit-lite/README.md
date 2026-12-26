# Orbit Lite

Orbit Lite brings Orbit's planning workflow and its 15 specialist agents to Claude Code and Cowork. It helps Claude run multi-step software work the same way each time: understand the project, propose a short plan, wait for your approval, hand bounded steps to specialists, check their work independently and report what really happened.

It is the directory edition of [Orbit Core](https://github.com/samjuniors/Orbit-Core). It contains only Markdown: one skill and 15 agents.

## What's included

- **The orbit-lite skill:** a planning, approval, delegation, verification and handoff workflow for features, refactors, debugging, reviews and handoffs. Claude or you decide when to use it, and it stays out of one-step edits.
- **15 specialist agents:** architect, backend, creative director, data, devops, frontend, integrator, project manager, QA, research, reviewer, security, software engineer, UX and writer. Each one works on the scope it's given and returns an evidence-based report.

## What it leaves out

Orbit Lite has no hooks, no MCP server, no scripts and no saved state. It keeps no plans, task records, checkpoints or project memory between sessions, and it doesn't route your prompts automatically. Those features are part of the full Orbit Core plugin, which installs from its GitHub repository. Follow the install guide in the Orbit Core README if you want them.

On claude.ai chat only the skill loads, because chat doesn't load agents. Claude Code and Cowork load the skill and all 15 agents.

## Data and privacy

Orbit Lite runs nothing on its own and sends nothing anywhere. It contains instructions that Claude reads. The agents use the tools and permissions your Claude session already has, and they follow your session's permission prompts. Your prompts and project content go to the model provider under your account's usual terms. Read the [Orbit Core Privacy Policy](https://github.com/samjuniors/Orbit-Core/blob/main/PRIVACY.md) for details.

## Safety

The skill and agents never bypass a denied permission. They don't install tools, change global settings, publish, deploy, delete files or overwrite your work without your approval, and they commit, merge or push only when you ask. A specialist's report is treated as a claim until Claude has checked the actual changes and check results.

## Support

Report problems and security concerns in the [Orbit Core issue tracker](https://github.com/samjuniors/Orbit-Core/issues). Include the Orbit Lite version, the Claude app you used and a short way to reproduce the problem. Don't attach secrets or private source files.

## License

MIT. See the [license](https://github.com/samjuniors/Orbit-Core/blob/main/LICENSE).

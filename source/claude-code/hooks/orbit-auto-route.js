"use strict";

const fs = require("node:fs");
const path = require("node:path");

const PROJECT_MARKERS = [
  ".git", ".orbit", "pyproject.toml", "package.json", "Cargo.toml", "go.mod",
  "pom.xml", "build.gradle", "CMakeLists.txt", "setup.py", "requirements.txt",
  "AGENTS.md", "CLAUDE.md",
];

function findProjectRoot(cwd) {
  let current = path.resolve(cwd || process.cwd());
  for (let depth = 0; depth < 8; depth += 1) {
    if (PROJECT_MARKERS.some((marker) => fs.existsSync(path.join(current, marker)))) return current;
    const parent = path.dirname(current);
    if (parent === current) break;
    current = parent;
  }
  return null;
}

function shouldInject(prompt, hasProject) {
  const text = String(prompt || "").trim();
  if (!text || text.startsWith("/") || !hasProject) return false;
  if (/^\s*(what is|what does|what are|why does|how do i|how can i|explain|describe|tell me about)\b/i.test(text)) return false;

  const action = /\b(add|implement|build|create|start|scaffold|debug|fix|refactor|review|migrate|upgrade|integrate|extend|resume|continue|maintain|audit|release|redesign|optimize|repair|update|introduce|remove|replace)\b/i.test(text);
  if (!action) return false;

  const quickEdit = /\b(typo|spelling|grammar|punctuation|formatting|format this|rename (?:one|a|this) variable)\b/i.test(text) &&
    !/\b(and|then|also|plus|tests?|docs?)\b/i.test(text);
  if (quickEdit) return false;

  const multiSignal = /\b(multi[- ]file|multiple files|across (?:files|modules|packages)|feature|refactor|migrat|upgrade|integration|workflow|architecture|handoff|checkpoint|tests?|test suite|readme|documentation|docs|ci|release|security|package|deploy|config(?:uration)?|new project|fresh project|application|website|api|service|desktop|mobile|authentication|database|schema|end[- ]to[- ]end|pull request|\bpr\b)\b/i.test(text);
  const debugSignal = /\b(debug|fix|repair)\b/i.test(text) && /\b(error|traceback|stack|failing|failed|failure|crash|bug)\b/i.test(text);
  const resumeSignal = /\b(continue|resume|pick up|carry on)\b/i.test(text);
  const actionCount = (text.match(/\b(add|implement|build|create|start|scaffold|debug|fix|refactor|review|migrate|upgrade|integrate|extend|resume|continue|maintain|audit|release|redesign|optimize|repair|update|test|document)\b/gi) || []).length;

  return multiSignal || debugSignal || resumeSignal || actionCount >= 2 ||
    (text.length >= 180 && /\b(and|then|after|before)\b/i.test(text));
}

function makeHookOutput(input) {
  if (input && input.agent_id) return null;
  const prompt = typeof input?.prompt === "string" ? input.prompt : "";
  const cwd = path.resolve(typeof input?.cwd === "string" && input.cwd ? input.cwd : process.cwd());
  const projectRoot = findProjectRoot(cwd);
  const isNewProject = /\b(new|fresh)\s+(?:software\s+)?(?:project|app|application|repo|repository)\b/i.test(prompt);
  const root = projectRoot || (isNewProject ? cwd : null);
  if (!root || !shouldInject(prompt, true)) return null;

  const project = path.basename(root).toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 64) || "project";
  const context = "This prompt matches Orbit Core's multi-step or multi-file project workflow. Orbit Core is connected and is the default coordinator. " +
    "The current project_root is " + root + " and the project key is " + project + ". " +
    "Before native file reads or planning, use ToolSearch to load orbit_project_resume and orbit_project_scan, then call them with this project_root and project. " +
    "For the proposed plan, use ToolSearch to load orbit_task_plan and call it with confirm_write=false for a read-only PREVIEW_ONLY result; only use confirm_write=true after explicit user approval. " +
    "One-file, one-step edits and quick factual questions bypass Orbit. This hook only adds context; it does not call tools, write files, or approve actions.";

  return { hookSpecificOutput: { hookEventName: "UserPromptSubmit", additionalContext: context } };
}

if (require.main === module) {
  let raw = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", (chunk) => { raw += chunk; });
  process.stdin.on("end", () => {
    try {
      const result = makeHookOutput(JSON.parse(raw));
      if (result) process.stdout.write(JSON.stringify(result));
    } catch {
      process.exitCode = 0;
    }
  });
}

module.exports = { findProjectRoot, shouldInject, makeHookOutput };

#!/usr/bin/env node
"use strict";

// SessionStart / Stop gate for the Orbit session hook.
// Exits silently, without looking for Python, when this machine has no Orbit
// database yet, so sessions in projects that never used Orbit pay no cost.
// Otherwise runs runtime/orbit_session_hook.py with the hook payload. Always
// exits 0 and prints nothing on failure: the hook adds context and never blocks.

const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const MAX_INPUT_BYTES = 256 * 1024;

function expandHome(value) {
  if (value === "~") return os.homedir();
  if (value.startsWith("~/") || value.startsWith("~\\")) return path.join(os.homedir(), value.slice(2));
  return value;
}

// Mirrors orbit_mcp._db_selection().
function dbPath(env = process.env, platform = process.platform) {
  if (env.ORBIT_LOCAL_DB) return path.resolve(expandHome(env.ORBIT_LOCAL_DB));
  if (platform === "win32") {
    const local = env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(local, "OrbitCore", "memory.sqlite3");
  }
  const data = env.XDG_DATA_HOME || path.join(os.homedir(), ".local", "share");
  return path.join(data, "orbit-core", "memory.sqlite3");
}

function hasDatabase(env = process.env, platform = process.platform) {
  try {
    return fs.statSync(dbPath(env, platform)).isFile();
  } catch (_) {
    return false;
  }
}

function readInput() {
  try {
    const data = fs.readFileSync(0);
    return data.length > MAX_INPUT_BYTES ? null : data;
  } catch (_) {
    return null;
  }
}

function run() {
  const input = readInput();
  if (input === null || !hasDatabase()) return;
  const runtime = path.join(__dirname, "..", "runtime");
  const { resolvePython } = require(path.join(runtime, "orbit-launcher.js"));
  const python = resolvePython();
  if (!python) return;
  const done = spawnSync(python.executable, [path.join(runtime, "orbit_session_hook.py")], {
    input, timeout: 8000, windowsHide: true, env: process.env, maxBuffer: 64 * 1024,
  });
  if (done.status === 0 && done.stdout && done.stdout.length) process.stdout.write(done.stdout);
}

if (require.main === module) {
  try {
    run();
  } catch (_) {
    // Fail open: never break the host session.
  }
  process.exitCode = 0;
}

module.exports = { dbPath, hasDatabase };

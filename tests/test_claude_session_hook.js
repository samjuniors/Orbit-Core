"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const hookPath = path.resolve(__dirname, "../source/claude-code/hooks/orbit-session-hook.js");
const { dbPath, hasDatabase } = require(hookPath);

test("database path mirrors the Python runtime", () => {
  assert.equal(dbPath({ ORBIT_LOCAL_DB: "/tmp/x/orbit.db" }, "linux"), path.resolve("/tmp/x/orbit.db"));
  assert.equal(dbPath({ XDG_DATA_HOME: "/data" }, "linux"), path.join("/data", "orbit-core", "memory.sqlite3"));
  assert.equal(dbPath({}, "linux"), path.join(os.homedir(), ".local", "share", "orbit-core", "memory.sqlite3"));
  assert.equal(dbPath({ LOCALAPPDATA: "C:\\Users\\a\\AppData\\Local" }, "win32"),
    path.join("C:\\Users\\a\\AppData\\Local", "OrbitCore", "memory.sqlite3"));
  assert.equal(dbPath({ ORBIT_LOCAL_DB: "~/orbit.db" }, "linux"), path.join(os.homedir(), "orbit.db"));
});

test("exits silently without looking for Python when there is no database", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "orbit-session-hook-"));
  try {
    const env = { ...process.env, ORBIT_LOCAL_DB: path.join(dir, "none.sqlite3"),
      ORBIT_PYTHON: path.join(dir, "no-such-python") };
    assert.equal(hasDatabase(env), false);
    const done = spawnSync(process.execPath, [hookPath], {
      input: JSON.stringify({ hook_event_name: "SessionStart", cwd: dir }), env, encoding: "utf8",
    });
    assert.equal(done.status, 0);
    assert.equal(done.stdout, "");
    assert.equal(done.stderr, "");
    assert.equal(fs.existsSync(path.join(dir, "none.sqlite3")), false);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test("stays quiet when Python cannot be found", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "orbit-session-hook-"));
  try {
    const db = path.join(dir, "orbit.sqlite3");
    fs.writeFileSync(db, "");
    const env = { ...process.env, ORBIT_LOCAL_DB: db, ORBIT_PYTHON: path.join(dir, "no-such-python") };
    const done = spawnSync(process.execPath, [hookPath], {
      input: JSON.stringify({ hook_event_name: "SessionStart", cwd: dir }), env, encoding: "utf8",
    });
    assert.equal(done.status, 0);
    assert.equal(done.stdout, "");
    assert.equal(done.stderr, "");
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

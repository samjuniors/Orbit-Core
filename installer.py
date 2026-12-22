"""Orbit Universal local project setup (see VERSION).

No agent CLI is spawned. No project code or Git is modified. Local MCP uses
Python stdio; file/config edits are previewed and require explicit confirmation.
"""
from __future__ import annotations
import argparse
import json
import hashlib
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
VERSION = '0.35.0'
SERVER = "orbit-core-native"
HOSTS = ("antigravity", "codex", "claude-code", "vscode")
SCOPES = ("machine", "project")
# Hashes of exact vendor-packed v0.22.0 stock files ONLY: safe upgrade after backup.
OLD_STOCK_SHA256 = {
    # Unmodified v0.32.0-v0.34.0 agent files emitted by those immutable installers
    # (all hosts), replaced in v0.34.1 when implementer agents gained write tools.
    # Exact SHA256 only; owner edits still block.
    '0ff56233040a1f9d8bca4271d9698e45958faefa0bdfd2ca31b9b7d7ad57d6cb',  # v0.32.0-v0.34.0 backend, CRLF
    '21b910ddf2535e92b221103c13799680459b862617b09d5d24ef0f8fe4929413',  # v0.32.0-v0.34.0 backend, CRLF
    '2615ed5e1671369e1a3d02566b6a36215274b5c2c37638aed09202ae03fd996f',  # v0.32.0-v0.34.0 backend, LF
    'f205d9c0a80917dba777c70944e7d46f48eab68923cfaf5d7546a26e1b0c852b',  # v0.32.0-v0.34.0 data, CRLF
    'b9ab293b170306a9565335c0fb8f437b096234ba85dafbb7f810bc0be4391a20',  # v0.32.0-v0.34.0 data, CRLF
    '0f2009067b0d3f895584fefb7386864c57fa520d2640f1a94e7d3b70c1964411',  # v0.32.0-v0.34.0 data, LF
    '56a9463e7a59dc19844f7753c5fb3bfca2f75b3dc23546529e4cda3407dbb7f9',  # v0.32.0-v0.34.0 devops, CRLF
    '27fb3e8aeb9da3a3ab229b69357745b2b07ff7a7f7b1e7ffd7b4fc5c48e90860',  # v0.32.0-v0.34.0 devops, CRLF
    'f86f9903f78daf9ec52c3b395e57cbca6dd7b5eb42c5c80472f1ca408bc261f4',  # v0.32.0-v0.34.0 devops, LF
    '328c8a793fe1b2ca028897acaff411c0e5b6ad67688df762d7e6e718816b67de',  # v0.32.0-v0.34.0 frontend, CRLF
    'cafe93509776eb8b408c12e1a2a169f3cb5ccb4d09b2669b3725ec608ac536cf',  # v0.32.0-v0.34.0 frontend, CRLF
    'a6b8fcf101e0dae3ed2e09bfe525fc2d71f179fe5f12aa7fb1348ceeb4797bff',  # v0.32.0-v0.34.0 frontend, CRLF
    '79fe1272c63635761535a71e76c68727ee99b0d3032057ffe5b65b40ed878119',  # v0.32.0-v0.34.0 frontend, LF
    '3829a46740850778b3eaf2612fd9042bd93ec7876f9acccae5a3ede2d107ffeb',  # v0.32.0-v0.34.0 frontend, LF
    'd8a66a2b70fdad3cc487087445e8e9be8d05f49584099657ef52b725e80a802e',  # v0.32.0-v0.34.0 frontend, LF
    'ee772bed74aa6cbad8ecd4e63552cd78037e4bef58f3d6a534b91847b9db93eb',  # v0.32.0-v0.34.0 integrator, CRLF
    '7c467d10e1061c6eded0312d074ae21f67ae7deb26f08eddd7305eaab07a48be',  # v0.32.0-v0.34.0 integrator, CRLF
    '743f56d0b509de4f54fd7429be7e1b97b344605281338446fb9deb77436e6f6d',  # v0.32.0-v0.34.0 integrator, LF
    'f6b8a64bbf77b82bb94d1d57e0977a29a51a2f81daedc05f64df2078aa591ed5',  # v0.32.0-v0.34.0 qa, CRLF
    'c2bb982aae0f7100f43ba582b9ec480fe16261425d5876fcafa639273be29243',  # v0.32.0-v0.34.0 qa, CRLF
    '95d897674736cdc4c7ccf11a45e170655cf6c2d895ed7b90202332f3d0a311a1',  # v0.32.0-v0.34.0 qa, CRLF
    '7e290ffd7e1931d86be68b079d524e577d133882194520131a0dadabaa3dd060',  # v0.32.0-v0.34.0 qa, LF
    '4aa0faa5ef8c698e06617fa1bd6345db36e95728cca809f6ed74146a4c433b05',  # v0.32.0-v0.34.0 qa, LF
    '6c6a9555d78206717575f3bbd25d6fd1864e6f4b19de539ea86fc95547447bd0',  # v0.32.0-v0.34.0 qa, LF
    '182eae11fd3ecba679a75efe0c272cf16f0d4b6b5927c24640cba0969eabc3fd',  # v0.32.0-v0.34.0 software-engineer, CRLF
    '41c22c8c055c7ff48671afd0f93864818dcc78353c9b4c02e67880c54b45feb1',  # v0.32.0-v0.34.0 software-engineer, CRLF
    '290d1bdc80791308f27c590ea0c06725467664144d7d83c372be22242d94d7bc',  # v0.32.0-v0.34.0 software-engineer, LF
    'ef4de54cbf0a2718f88eba20b0e3e50c029fe8018b07104236b3493ef55fde13',  # v0.32.0-v0.34.0 software-engineer, LF
    # Exact stock reviewer/research agents shipped unchanged from v0.32.0
    # through v0.35.0 source, replaced by the v0.35.0 reviewer-interop and
    # research-first updates. Owner edits still block the upgrade.
    'be0d3dfc8df1475ed9aefa8274d404dfd1e629cda099e2ce24d10e9397f07c26',  # v0.32.0-v0.35.0 reviewer, native, LF
    '38aac9d911ba964f222224c54df68d871ae59dc6bbba7c658c47a87d98be5f6e',  # v0.32.0-v0.35.0 reviewer, native, CRLF
    '8dcbd3e7ed0e28e07550eb94d98f829f04e8d5f35e510a7ecc72255054b9339e',  # v0.32.0-v0.35.0 reviewer, Claude, LF
    '4130d702cc73afcce9c7b6ca97a337656da8b38ce047a95105f1e418201682e0',  # v0.32.0-v0.35.0 reviewer, Claude, CRLF
    'ff306ae515d16e540b937212c1428c72110b5ec7088b6a5f172bb823e73e2e60',  # v0.25.1-v0.35.0 research, native, CRLF
    '57d43e53745fd87b864153d52690b5f6a75b5872ecd9d55bcd952d9b8a52e58b',  # v0.25.1-v0.35.0 research, Claude, LF
    '9a49cac9d5b0ee3d45a3d7a659e36977bf4dce34204789746af50e42747c2cec',  # v0.25.1-v0.35.0 research, Claude, CRLF
    # Exact preceding stock agents from v0.31.0 and candidate a3a3fa7.
    '898bb2227baa37e6b8b0c4dbde7cd54ac34cb2957afbe9e9b7bac3e65f9df184',  # v0.31.0 architect, native, CRLF
    '28018a8ae9df42abe76e9cfc073795090b85bc7a5cb4fcec8ed658582fdc55d6',  # v0.31.0 architect, Claude, LF
    '35341a579928d2516fb71ed5640ab13fb490d1601cc80b65020e2685a295704b',  # v0.31.0 architect, Claude, CRLF
    '0ae0ce4fa9f5f82d18485e1d6e4302e4a39397605744a4cbcf2844fcdba80062',  # v0.31.0 project-manager, native, LF
    'ab30e01b73dfa4a4899e0eaeb4dc38430499f2a507cc128722de7c23cc7b0631',  # v0.31.0 project-manager, native, CRLF
    '7b257ab7340b7704c49388d5ac8e2c5adeafae265b8ff22fd23f582f782f3d72',  # v0.31.0 project-manager, Claude, LF
    'ff57bcbc5a05ee51dc2525552bee5656feeb67f88acf60e4443a4c19e961de9d',  # v0.31.0 project-manager, Claude, CRLF
    '590b2e4838465c0157b918c44f6dd890006e8d5e60505f98d12b868f4fad27d3',  # v0.31.0 software-engineer, native, LF
    '5a3dcd57f95c59b772c071dbe94a18d531efd0b731135647e7a3d61d11f895dc',  # v0.31.0 software-engineer, native, CRLF
    '8c981a4fdbd702a6057766f035e8c3024551c2191ebaa6272581df8494f55a5d',  # v0.31.0 software-engineer, Claude, LF
    '0f5cef7ff7c06e7a0df7a8b59fe2263027db3ec53b2aa0c78c986a4e3705c43e',  # v0.31.0 software-engineer, Claude, CRLF
    '0c6b4531b99b551c6f81c942aa6862d1c15eb96e631f9584b481b6cf0e578430',  # v0.31.0 qa, native, LF
    '23caf8f59ddf8f2f70572f6ba9058ba2cc144d833d9ade9f03d34d989dbed7ab',  # v0.31.0 qa, native, CRLF
    '3c0f6cbcdd7c745243fbeb7efaa616036d7190ae9a92e0cf40fe6a83ef64ba37',  # v0.31.0 qa, Claude, LF
    'fa6374cad3b7ff40aa0ef4cb6f68c3fa1d2059b27ba63355237151e69460b2c9',  # v0.31.0 qa, Claude, CRLF
    '24458c2d56542a86aaa79e4587dd1e946c4eedd466605196fe509e5a9608710e',  # v0.31.0 reviewer, native, CRLF
    'ae2ac83210c557d280897628e9dc203f4dd044ddb364d4f2291e825cc5d78f8b',  # v0.31.0 reviewer, Claude, LF
    'a05736d4ecc17891175552625aa66ec50324b1c1f39a032bd518d5dd28f4c789',  # v0.31.0 reviewer, Claude, CRLF
    '33f1fa46988aa026819674025d6411fa7072fdac4e6bbd3565e4d66d2c40f032',  # v0.32 candidate qa, native, LF
    '005e5b2c8fa2b089399b468dfc9062d5da0fbfbdc4a2d4ae8f19a620b3a6b6f8',  # v0.32 candidate qa, native, CRLF
    '5073319abf607db7f69eeeac9c6bdb53863ec422d4def6be43b6c3db7a7f119d',  # v0.32 candidate qa, Claude, LF
    '49ccba9445d6860bf4705d9734111c97346fa8e7df39e0d665fe81a0442f301d',  # v0.32 candidate qa, Claude, CRLF
    # Exactly verified installed stock bytes from immutable published v0.31.0 tag.
    # Upgrade only after backup; any owner modification still blocks.
    'b6879ab36e338af7d9a3292da1a02ab806a79d851ce35a7179930178563f8cf8',  # v0.31.0 project host stock COMPONENT-REUSE.md
    'db68b4ed437d8ebe5373201368b270939d0f96381fd9e926a6c60257c212f48f',  # v0.31.0 project host stock INTELLIGENCE-AND-ROLE-SELECTION.md
    '337a829f64008ddb4faf6981ea454219fc57f8e35075d4ef11a4b6ba02e10e9e',  # v0.31.0 project host stock NATIVE-COORDINATION.md
    '5cc37b7f2c5bb3360383ec6889cb0159f290694f88dbc6bbc9a8fe61d863e6b1',  # v0.31.0 project host stock SKILL.md
    '693f90e5cdf0c05b04210f0cbbb17e8ae478105c03c309a57bc4933addec97cb',  # v0.31.0 project host stock SOFTWARE-DELIVERY.md
    '962e4b027553811e93a0669889f26f84b18d15020dfd7c40604b01a6e1a2ae1b',  # v0.31.0 project host stock TASK-LIFECYCLE.md
    'e402a46c24937b2a15476275cc4799fde9da85f7ea7bc3e94a2eae282433c2ff',  # v0.31.0 project host stock orbit_cli.py
    # v0.31.0 official unmodified Antigravity agent bytes (Issue #130).
    # Exact SHA256 only, verified against immutable v0.31.0 source. Owner edits
    # remain unrecognized and must still block before any file modification.
    'cb22cb9021995e7814fdf82da38539065b759ec885c21ffb0e392d3dd4bbe600',  # v0.31.0 native orbit-creative-director.md, LF
    '7ffa5061f3192ee8156ef4bee44ed65bbf72e5219363034b4338816216bb59e4',  # v0.31.0 native orbit.md, LF
    # Unmodified v0.32.0 Antigravity templates replaced in v0.33.0. Verified
    # against the published Universal Setup ZIP and its checksum.
    '1e7c35791fc861969caefcc6ef5976f89e4a459c930f816fd64350cdf0c8a55b',  # creative-director, LF
    '3747cc7e7676bf4ef705a37e9b6f7fc0a890f2c5875e4593f98f842cd941eee9',  # creative-director, CRLF
    '98fc649d1747e7d4dff04697ec82d1b061a83ab1b1ce3bd300dcf190e8357b2e',  # frontend, LF
    'bdc655181cab355f3269f1691b2c492b124dd42261c19dce53413b10c091483f',  # frontend, CRLF
    '08c46fda5443aa0a8a92c334bc8a3ca2fa23ad618f3c55391f86aa2905f8a3c9',  # qa, LF
    '5c0295bb6ed7c7ec33ce2d352323d2d4133a20e71568be30e2dc635b09379403',  # qa, CRLF
    # Published v0.26.0-v0.30.0 immutable release updater/GUI stock bytes.
    # Include official ZIP LF and exact Windows CRLF forms. Only full SHA256
    # matches permit backup-first replacement; any owner edit still blocks.
    'b82796f88aeac5eff826573d43389af16a4c4aff20bf794c8052e82f80fa789f',  # published v0.30.0 Antigravity orbit.md LF (verified against installed file)
    '228da78ad32c36d15de0152ae8385d6db25221c695f40755e3f1b27ad024c698',  # published v0.30.0 Antigravity orbit.md CRLF
    '1e704136cf1cc7a7635c70a47f031b8920de585335e5037440ab6c436b4b5319',  # v0.26.0 orbit_cli.py CRLF (also exact prior tag forms)
    'e0cc8d6962fe8c6d8b06900d237bd51437aa0af5a6254ef6e22343d4dd289e99',  # v0.30.0 orbit_update_gui.py LF (also exact prior tag forms)
    'c9c9ac90e2eb60e7cd91b975786deb9a06270deca5f28186c412a37f77775f0b',  # v0.30.0 orbit_update_gui.py CRLF (also exact prior tag forms)
    'bde59e3bbe62976c1d1d6904459ffe3798946678311b1399eba2bb189448d524',  # v0.30.0 orbit_cli.py LF (also exact prior tag forms)
    'de6e74a86bb3d7cd5909aa9143a11b3b57680e48360f7400d1deef60bdd6d075',  # v0.30.0 stock Claude orbit-lead.md
    # Byte-identical Antigravity agent definitions from the immutable
    # published v0.25.1 tag, verified against the actual Windows install.
    # Accept these stock hashes only for backup-first upgrades; unknown
    # user edits remain blocked without any wildcard or prefix matching.
    'eecf1296589f28bbe760f604d8a13fdb63edb53175825232698e768627e60883',  # v0.25.1 orbit-architect.md
    'f89ada629e70e5faef0e4b4c3be2d2fb9b08293f924a3930137c8997f92d6e5a',  # v0.25.1 orbit-backend.md
    'c8e228b918063e16d0234086a0a784bf9e5d8f776cb494fcf824796cefd82f36',  # v0.25.1 orbit-data.md
    '1f053826ef91a896af356a019ebf3a37e6cd0e41a73ac6c01f45504f5b43f241',  # v0.25.1 orbit-devops.md
    '86483bedaeeafe01ad00f504c3717b986a9c20635108db12575ac41f145774e9',  # v0.25.1 orbit-frontend.md
    '2c2708932582b658b9a81aa39f3aee600e3e359a359395648ab474b3fb20d8b9',  # v0.25.1 orbit-integrator.md
    '5e281544c7bcd1a6ae5aa2d606e4be380fe63df8a77fb7bd9385827d8d9f70a5',  # v0.25.1 orbit-qa.md
    'cca00c050ede41d92b6ac9ce15c4db749d57b8081a92025414621b46bca530be',  # v0.25.1 orbit-research.md
    '6d1ffd5da18d6a896d4a4bd9afcb7397d639b370544e369faa63e639b353661d',  # v0.25.1 orbit-reviewer.md
    '67c46598dd13a0c4a522365fd9729bc2558778ecba75865f29b9fcd7366630eb',  # v0.25.1 orbit-security.md
    'aeb948fbef1da6c9beb64a8d9328c444b9f8212505c238ca1b16cc7e2aea086f',  # v0.25.1 orbit-ux.md
    '937ba9abd1e042640d5694748a2222edbc8436443ac79288f5d2030f2a83f8a4',  # v0.25.1 orbit-writer.md
    '93850f3fc0a5bb5067cd00a68da5c7bfaa6b8dd3b1078d30046ab1b62643349e',  # v0.25.1 orbit.md
    # Exact byte-for-byte v0.25.1 Windows CLI after the repository rename
    # Orbit-Core-MCP -> Orbit-Core and CRLF normalization. Proven against
    # immutable v0.25.1 tag (2026-11-05). This exception retains backup-first
    # upgrade behavior; it is not wildcard approval for customized files.
    'a0c7748caa60b49c5af99ace391011798a3c64c7d7b851d8aaa1bf63516d984c',  # renamed v0.25.1 orbit_cli.py, CRLF
    # Exact unmodified reference bytes emitted by the immutable v0.27.0
    # installer, independently observed in the disposable CI tag-upgrade
    # fixture. No wildcard file names or digest prefixes: any owner edit
    # remains unrecognized and blocks the entire upgrade before writing.
    'f3fb5178201dd0d7ea73f1897756624eb387d4ce8b767ceebd1630636a6bae4d',  # v0.27.0 DOCS-AND-CONTEXT.md
    'f5c9a5933b95a4b12c54a9b00541a9ce0dff491c1f7261c451dc75f291fc2049',  # v0.27.0 HANDOFF.md
    'a3a4d91df21f4b6bdc694e7586c6e058be01134b8f84c8c47445cfd49fdfa128',  # v0.27.0 TASK-LIFECYCLE.md
    '183dd19ed5f35ea4bc7c4e01e1c57274ed062203fbed8a7815608bb6de9dbfaa',  # pre-portability source/runtime/orbit_mcp.py
    '67ee9124509c2ac854a22649dbb5c690ee69f78f79754f7e06377336f34029e6',  # pre-portability source/runtime/orbit_tasks.py
    # Source-verified intermediate official agent templates, commit 7e1372f.
    # Includes Windows line endings and Claude conversion; owner edits still block.
    'e5bed463ed9e7b9198edeca1d1c15b1ecc36fcdcb69cf465d25bed3334d45869',  # orbit-architect.md, native, LF
    '07c77ce4769eff768b5a7be898efc0544af074ebd070df1d192fad597a1df91c',  # orbit-architect.md, native, CRLF
    'a0e4f671eef0c7db9dcd9bf94bd496cae9cda9840484690762831efaf76f415f',  # orbit-architect.md, Claude Code, LF
    'db10fef153d7dbce79476c596f5828d8dc99d852751cef7eea9e0ac8f11e067d',  # orbit-architect.md, Claude Code, CRLF
    'd9966db5e4f7dc852dc55d443c6c3b620a232f18342ad603884bfa3336ca00ce',  # orbit-backend.md, native, CRLF
    '8a29356c671eeedd3ec1e49c1136fae5c74b80c09a7f36dfe4011e10c64556ba',  # orbit-backend.md, Claude Code, LF
    '72b8d26456da95426847e6927352aab43f5c02679b5d9b3b5504a93b320ceaa9',  # orbit-backend.md, Claude Code, CRLF
    '1f9191748666736860be0ba048f1b3bff0be0c17874dc023f7eefcbcaf2f5feb',  # orbit-data.md, native, CRLF
    'e6b563e700e9e30f30c5b9455a4ce21d457405a993b682c581f69932927928d6',  # orbit-data.md, Claude Code, LF
    'd5b48c7bb144a812502604877f450b665082fa436ddc9e559cdf50364734583f',  # orbit-data.md, Claude Code, CRLF
    '927eae2317e938acb9b59c50db4db949d01dcd93d9171e22a5922091addc37a0',  # orbit-devops.md, native, CRLF
    '87db755c0021ef3f8e174cd6dcb52cdca962064ae83a3c28cf367f6269dc4c9d',  # orbit-devops.md, Claude Code, LF
    '0070d6cf0fb00cd6dd8dea4168597accbe5d17e85d4a26f55e769b2c618f2871',  # orbit-devops.md, Claude Code, CRLF
    '8f073c7d1535b3e607841ff7eff27f52606073ceab93cd269acc5c1cd26fd2ee',  # orbit-frontend.md, native, CRLF
    '2bb51d5063ee45dfc3897f2377fe82ea6adebaa5b1e8fc50f98a0ae1609cca9c',  # orbit-frontend.md, Claude Code, LF
    '95c9ec95e140cef921e7837441a3f2f3c4645f5741981087437047bf8020190e',  # orbit-frontend.md, Claude Code, CRLF
    '2b143e276dade0c48f19c4696e6c301bb65f2da04c689bb12e798132408cde32',  # orbit-integrator.md, native, CRLF
    'c9176f7118ce5f60c40cfad902839ae3e981d1f26ea3fe5e08e6cdf51f556cf1',  # orbit-integrator.md, Claude Code, LF
    'e2ffa8c26cbb2ad0f6da2db74ad00602ea091bd44dc12e5df5bd324ce5271b8c',  # orbit-integrator.md, Claude Code, CRLF
    '2fe2de371093caa3fa53237afeb4fad0ff9a338438f88d3517874d5bde69bce9',  # orbit-qa.md, native, CRLF
    'e875388d8c87772d0f2a5227417fe02ebc5a7cf53db9662c382a276434912eda',  # orbit-qa.md, Claude Code, LF
    'ff6e2f5c777fd3aaf1c41324032bdd07bc6fa75d789b82f560f16407130aabab',  # orbit-qa.md, Claude Code, CRLF
    'cab6faa188086fd592de4c2c4d90232ce67ebb643e5f2016592605c14f62c3c9',  # orbit-research.md, native, CRLF
    '23c9cd5e7382fe78ebd547448afa4b5415c02c212e597ce4f00b85dbb8c86814',  # orbit-research.md, Claude Code, LF
    '685a7a1c0d3787711bad86a83d3d7efef184dc72976f1969a406c91c50762ba6',  # orbit-research.md, Claude Code, CRLF
    'e7c21456a057fb1400c1afa1e1d364931043db28ac9d50a6f5a74d0b7b209ec2',  # orbit-reviewer.md, native, CRLF
    '20ac2c8969c897aec4880183280e68e12bf49045b8d647d4af91df23b2f6f963',  # orbit-reviewer.md, Claude Code, LF
    '9d922eeffb0d296990162ca958953f952d590578c46e3b5948aed92ecea81195',  # orbit-reviewer.md, Claude Code, CRLF
    '01bdf9a23493be364d4e1b6d9c6268cad4dd8bf41347de7737aefe05ae34c3e0',  # orbit-security.md, native, CRLF
    'ccf467cfb29238a4b11845b9c2c7bb6db14ea8c9bb7d51c0f11d36b5e44b278e',  # orbit-security.md, Claude Code, LF
    '06d93020ade5e7ca381cf4859e08f6a20c8ce305bb486647bcd8d6d18cee2bbf',  # orbit-security.md, Claude Code, CRLF
    'da068886b64b59be374d6378487ff1814613b4b7a7e437103fac2d9725cc700c',  # orbit-ux.md, native, CRLF
    'a959c702daa1be2db7063adc5da2a4eb471998b4245623d18825f6dfbd31ce83',  # orbit-ux.md, Claude Code, LF
    'a4eda89055c9972dca0ff3429bf7f775a8baf0220759ab9d1acfb6cb43ec576f',  # orbit-ux.md, Claude Code, CRLF
    'e44743a5fcbfa795e3c3ec6a0fb8c355ab045de8c0a0619bb2292fdf2dfbc966',  # orbit-writer.md, native, LF
    '709bec90b7fcafe7ad0a2e42a2ac966e50a1d2276626ea6ac01cf98160e46226',  # orbit-writer.md, native, CRLF
    '14155bf1bbd96e3d51575efe3143ced9ab0a0b5f96c558b30cac03a6491e4e27',  # orbit-writer.md, Claude Code, LF
    '409c92b3d6f452d0e38e7df312042832bf0c63fb4d8f3cfc1510600345a359d1',  # orbit-writer.md, Claude Code, CRLF
    '65e2798b9f38770a6f9fe5cef336ceefe04b052e02d5536fdd22379385f00fac',  # orbit.md, native, LF
    '446ffe8ed57d06dd8f2ca8186567c8aae65f375a52a56f0762a4c814b88e8486',  # orbit.md, native, CRLF
    'd8ce7b0d85364a7dab39e642b64ceb2571d4c42865b3f9a2d46b55cd0e89574d',  # orbit.md, Claude Code, LF
    'fa7b276fbc47da9fcabdf4d079a3e2dba4c1e6fd55816d463a2d97978f757998',  # orbit.md, Claude Code, CRLF
    # Exact source-verified stock files produced by the immutable v0.24.1
    # tag installer. Calculated in an isolated prior-tag installation on CI.
    # Only byte-for-byte matches qualify for backup-first upgrade; any edit
    # by the owner still triggers manual review rather than being overwritten.
    'fe05b82d899ef63d9cf79b9c8fae20cd70d7cb1b850f7fe68503a0f4fc899db7',  # orbit_cli.py
    '25a4370768eda1397c3562431d51dbf402ee1d1e8f5461ebc667260bc0c70427',  # installed orbit/SKILL.md
    '83465a5f4a9fbcf99bff5739f9864cb38ce336e9455d4f2b1465e65c7e8820ef',  # COMPONENT-REUSE.md
    '2f81e2dcb796a3eb432464a51eb245a068f9e5bc245d7ce2e8379de093c3d802',  # DECISION-ROUTING.md
    'a9563ac5429776eef9bd5707156c677e60a4be1ae6a58bc923f32253f9753eb6',  # DOCS-AND-CONTEXT.md
    '240c938ea40da8126a56e4adceb59ff5081b4560fdd10a2b9e63ac1aed564d43',  # PRODUCT-KIT-ADOPTION.md
    '2c1436556ab6450f23a85067daf05b1c10850d7ec2e9a4045de81594e8569dd0',  # PROJECT-INTAKE.md
    # Exact unmodified project-host stock files emitted by the immutable
    # published v0.25.1 tag installer in the disposable CI upgrade fixture.
    # These are SHA256s of installed files, NOT a permission to overwrite edits.
    # Retain existing backup-first review and refuse unknown/customized bytes.
    '8964fcc25fdf2bd4febee41d2d6d9b5b6536245264daef9b0678956d252a1f54',  # v0.25.1 orbit_cli.py
    '56b0aac2f4e092d5425c3eb6594c2ebc184442ffce63050fd327e9bd0350abd9',  # v0.25.1 installed SKILL.md
    '2ba28070239300b080994879a8df81996172df90c5910ad346c76114252fd2ff',  # v0.25.1 HANDOFF.md
    'b45ad9da0a259838c16a84ed8f4f3440973761e9bc1174e82527d10206d8c418',  # v0.25.1 PROJECT-INTAKE.md
    'ab5dd7d29724a966f80dbc0c540be6c3e7042671959d5d85e266d8b480d98829',  # v0.25.1 TASK-LIFECYCLE.md
    # Exact official v0.26.0 stock TASK-LIFECYCLE.md (verified from immutable
    # published v0.26.0 tag). Modified files still trigger manual review.
    'f8d5293d2869f01008b4126b80d1c0e2a11e049fe72019daa51624864343876a',  # v0.26.0 installed TASK-LIFECYCLE.md
    # Previous official Edge/Chrome QA candidate (c027e73) stock files.
    # Exact SHA256 only; unknown/customized content remains protected.
    '8fb102a9b367332ef92d9f1204e69996f6ef1bee033354dd1971735ccd46ba1a',  # source/runtime/orbit_mcp.py
    '56b544b943add6fe3a321ed74f694de0059b35a1fe1a497195d81560b6a7b31f',  # source/runtime/orbit_browser.py
    '5310720aa06c6d44a4cd18065f2b6da74b1284e4478f12e7be7a5aba1679276f',  # source/runtime/orbit_build.py
    '88ac4083b7fea0739355812f9f8c0d83c0e24591c23a96fdec025f8521c508a6',  # source/skills/orbit/references/HANDOFF.md
    'de6db388c651f35cb4f93db887e7f27b5453ea37e0184a1717a933e1f40b560c',  # source/skills/orbit/references/TASK-LIFECYCLE.md
    # Recognized previous unmodified v0.24 files; upgrade after backup, never overwrite owner edits.
    'f6a4bd3c1e21d936403954b273d7e882dc897211e2da471ec8360e6639ee45a1',
    '0f929f83c43c11b46a666387dd3d7581e081876a4cf401e2f2928b1a3f97f85c',
    # Exact previous v0.24.0 stock files for optional agent-browser support upgrades.
    '0f929f83c43c11b46a666387dd3d7581e081876a4cf401e2f2928b1a3f97f85c',
    '81bcd52a57163a9b071212a02ca9421a4df832ef6cfbaee9ff62dc46dc19aaa1',
    # Exact previously distributed v0.24.0 test candidate used in the user's
    # Windows installation. Only these immutable hashes are eligible for an
    # automatic backed-up replacement. Customized files still halt setup.
    '1e384ca291c3fe20cc2a866f103abbc3139c1c5feffc250c3e6999975dc3754a',  # orbit_browser.py
    '508186df8c690bb3c64b147a5163399e42824ac251543a82f5482c427331171a',  # orbit_mcp.py
    # Exact official 0.24 candidate files for backed-up in-place upgrade.
    '17378035a0ced4e4f8589875ff69df8ae2d83b228f3b8c41674f027c9ab183db',
    '5e738a0eafc8e3c553f3f85815c41d573d39bfab5dd4977f3eeb9722393b2b96',
    '526a73c0441248c44a1355d59311bf2e0adfb3312152fe0357ea12e80bb4d063',
    '7290549872effa8d2cf533b7bd5ba6e34a1d7eb710afd3f7d8f1c28ff3bda267',
    'c2c9c7a9d93f6d3788ebf309ad67054d75f82c5d67e9c65e016a207f0a31e482',
    '75c22c8fc6100605940b210eab5d3e0f23006db5c0baeb41566f08c6ff659992',
    '5b2ec9bbbfd3fc5910c6bc2648b670e4a91c131c2f32df7c6fe67614ffa90095',
    '670b6b91414af8ce40c9f521d487776daef2d92a4dcaa461b55d8b1e7f35658f',

    '36b2fda1614b658e7f15e3c80c63e50f6727e2b3f013e6b2d7ee30fb2768d6fd',
    '063ff538079f946bfba162f610f5d10728485c77d6d8126cabaa95c8dfa98822',
    '096c989e51db5c0f123aee197e3c65456a0e5508ec7902a50ce8a5cb3aefc17e',
    '0ff44846a5d26607bbed8d1d3f506e898546e13a614b76962c6029a02e195c44',
    '10fa370a50e8cdc3032c40f5ddec3e221c2999656a7158f5585b053c0dbd67c9',
    '17378035a0ced4e4f8589875ff69df8ae2d83b228f3b8c41674f027c9ab183db',
    '23c88ebcac418d20857737265a900c30c18851bfd0ef4fd27f77f76f6eb59439',
    '291f371c54a393ca37ed90b60a043dd7b61aae1c41ccbcc14624954c2c12f812',
    '2f47b90bc026ee0da72facd7781b6730246986b69226df7b4908493f4c3c4ca3',
    '3413d2f2571460657a1e90ee714e2d4ac8b9223bc0d6c255d2e9e4c9ed57002d',
    '3705b983148983d3d35a9b4dbd53c9cf704a3e445143f79842145a663062ca2f',
    '38662fc36fd3a48d698fcd2039e10a2c6dfb304b0b4050a707237faf033ffe30',
    '38e3094ab64cda3a81ff6d9d84c4dde26620e80f371e84a9fec82c25dcb8cc2d',
    '39ecb53621d44bf4e573cff5362b04250a1d3100f65d62c3ecb1c4573c9fcf23',
    '3c6965f344fd4e8536391f97ef7388c51ce6e3dd385498b467ebe43e8245ee79',
    '408f244154cd9886f838e8c288e4d4e60ac82327c066263c2edb88400e1cc6f0',
    '4433fbbb27920a5a89e3c27a130bc3f921775687cafbdea5009f27181ef0bfc5',
    '4710a7fa63678f3d8a75e68e49ac3e9142895d21e4b7624612d082f0d857663b',
    '4b0b06086e34eb3769fd09fcf05cb3a3d133ee2b3859822f3b26dc62aea702ef',
    '4e439caf19e4fffa036b60c13c346f7a6199cf20b5929948631286c6a5839a3e',
    '5269a660c24014f3978d876193e56caa404496ac00701a3197b3616bd818a9b3',
    '56337132ae0887cb30eae7c0755563645fab1580e23119ad0ca7861d74893bac',
    '5686839ccddc37932d98a68cd79fe7b673a86183ac6bea93d0e92a47e0bef55e',
    '6adbe3688181d077fc33f04800b13e334ecb49a0a7450dc91b741ce2a61122b9',
    '6c4d8d33a7503ffc18fa22460b9964af1a559c2a192e5090afeee57a58eb339a',
    '6d96b9f10655a1e8e711850f5403a7add8a8257d4f3bb5ba1f215b82b07f8099',
    '7db286c05dcd8bd77a4585f2ad387c04107aff132d84f394faa4ed6bfaf88314',
    '81bcd52a57163a9b071212a02ca9421a4df832ef6cfbaee9ff62dc46dc19aaa1',
    '85a3599bc5c43dfdb22f14cf9b73655417292c6f4fe91961c9fe051b27f0c604',
    '86e14167e128f639fdbe8652607cf52e30bede136fbf556a20236b769421ed89',
    '90b965281ac32b4ae86233fb8d555cccf3dcb424ca0e7123bf5cdf45f008c370',
    '95906cb1cda92139f4154303f319a0fbd489dd15d720edad3dd0fcf28591189f',
    '99ee594c18af3e5a03209c395b59fa4573a9c75c42eb0a7ae9eff3e9c6cbdbf5',
    'a3661107a54f45efdb4c5c24364e9e5939c2e42c49be91695675473a33b256aa',
    'a9db9aeeb44bef29a1d18918762b4155dbc9d5c2aee02b2a8561f9759e15ac02',
    'ac3c4581f27583552db2a74ed15622475ec0c384718b11888b1866dd98d3cd37',
    'bdcdfa4f608ffdecc96be6fa03c2950836060f530a39605dfbd59f9140b31e4b',
    'c6664ae0e2e9d697ff2946b176a6e0b2e9c5b05c78e185117ddc997fd5803714',
    'cbecb60f81d240f4941a329858e67bdb9ca17b2107134a430a486d1020e82911',
    'ccb45ee7d77d780b2393011425acf4f9b7df4d92bb3ce4a7cce9ee600c26cf49',
    'd258c8983def9b969d5a1ecaa6e02572f31ad9a3815c9d683170bf6455ce9443',
    'd691d0b30b5cc6fd40557f31de46c5c1963eff698dba630812f9a76a03f04c35',
    'de6e74a86bb3d7cd5909aa9143a11b3b57680e48360f7400d1deef60bdd6d075',
    'dec31c1a6657466fc11269e75f880bc09e65a9bd2b4a5b382c602387d2a063f3',
    'e5fb9af237998b0691a88309f902f9d49ba36e1080746b489c23ed3848b68c70',
    'ea012d2f45049bc7d3433c775da6aaff46955a1ff0827e4f311f120bde204d3f',
    'eac64b2c255bdcae6ee64d41708f3adf21d4b7b0623cd5ddb0c1281a2f148071',
    'eb98bde2a77696dbcdd9541f890ae5993017de4bab42acb979e1948c46ccbfc0',
    'f151a221c0a282a2a79cc3dcbfffe75aa9dbb635e3c7195c03bfdb025c41ca47',
    'f19689b6d352ef5a34f165a99c8b4ac624a279e7c39ef5b3cb33f92122888b03',
    # Legacy Windows batch launchers that invoked `py -3` directly.
    '835aeebbd58110b9476ac77a83f7de907a3fa840a24386f45837a82f6c9779b2',
    '58b821a9ba9bb32f66c4cf09a800b5f87fe1392b26e7973c90f04b9ccf302df1',
}



class SetupError(Exception): pass


def python_binary() -> str:
    p = Path(sys.executable).resolve()
    if os.name == 'nt' and p.name.lower() == 'pythonw.exe':
        p = p.with_name('python.exe')
    if os.name == 'nt' and any(part.lower() == 'windowsapps' for part in p.parts):
        raise SetupError('Microsoft Store WindowsApps Python alias is unsupported; use Python 3.10-3.13 from python.org or set ORBIT_PYTHON.')
    if not p.is_file(): raise SetupError('Python interpreter not found')
    return str(p)


def user_home() -> Path:
    # Override only useful for isolated test environments; standard install uses OS home.
    return Path(os.getenv('ORBIT_SETUP_HOME') or Path.home()).expanduser().resolve()


def runtime_folder() -> Path:
    base = os.getenv('ORBIT_UNIVERSAL_HOME')
    return (Path(base).expanduser().resolve() if base else user_home() / '.orbit-universal') / VERSION


def check_project(p: str | Path) -> Path:
    raw = Path(p).expanduser()
    if not raw.is_absolute() or raw.is_symlink():
        raise SetupError('Select an existing absolute, non-symlink project directory')
    root = raw.resolve(strict=True)
    if not root.is_dir() or root == Path(root.anchor) or root == Path.home().resolve():
        raise SetupError('Select a specific project, not home or the drive root')
    return root


def check_dest(path: Path, root: Path) -> None:
    if root not in path.parents and path != root:
        raise SetupError('Refusing to write outside project root')
    for x in [path,*path.parents]:
        if x == root: break
        if x.is_symlink(): raise SetupError(f'Symlink destination is not allowed: {x}')


def toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def agent_claude(content: str) -> str:
    m = re.match(r'\A---\s*\n(.*?)\n---\s*\n(.*)',content,re.S)
    if not m: raise SetupError('Agent YAML header missing')
    f, body=m.group(1),m.group(2)
    name=re.search(r'^name:\s*(\S.*)$',f,re.M)
    desc=re.search(r'^description:\s*(\S.*)$',f,re.M)
    if not name or not desc: raise SetupError('Agent name/description missing')
    n=name.group(1).strip().strip('"\'')
    d=desc.group(1).strip().strip('"\'')
    if not re.fullmatch(r'[a-z][a-z0-9-]{1,70}',n):raise SetupError('Invalid agent ID: '+n)
    return '---\nname: '+n+'\ndescription: '+json.dumps(d)+'\n---\n'+body


ORBIT_SKILL = '''---
name: orbit
description: Prefer Orbit Core for software project lifecycle coordination: plan, implement, debug, review, resume, delegate specialists and checkpoint. Other MCP tools remain available for approved specialized tasks. Use for new apps, debugging, review, handoffs and resume.
---
# ORBIT — universal host adapter

You are the lead project orchestrator, using this host's current model and native tools. The Orbit MCP is a task/memory service; it does NOT spawn models or execute app code. Respect the host's permissions, sandbox and user approvals.

**Orbit-first project coordination:** For a software project lifecycle request, start with Orbit's connected project context, planning, task ledger and checkpoint tools when available. Other installed agents, MCP servers and skills are *specialist capabilities*, not automatic replacements for the owner's selected coordinator. Use them when a task needs them and permission is granted. The user's explicit choice of another agent or tool wins; never suppress, uninstall or override other plugins, change the host's model, claim global tool priority, or bypass host policies. If Orbit is disconnected, report this and continue with native host tools rather than pretending Orbit recorded work.

For new platform, stack and UI decisions offer recommended answer **or Custom / type own words**, then record exact user wording with orbit_intake_answer and ask only necessary conditional followups. Use orbit_decision_route to compare existing platform components, audited prebuilt libraries or custom design for the actual product type and accepted stack. Use orbit_model_route with real host-reported model names before significant delegated roles when supported; this MCP does not change models, install skills, spend quota or verify entitlements. New type-specific workflows skip irrelevant browser-only checks for native apps, SDKs and OS platforms. Load references/DECISION-ROUTING.md only on a relevant decision.

On each resume call orbit_project_resume once and read recovery.status/next/pending_tasks. If its `update_notice.status` is `UPDATE_AVAILABLE`, show the published version and offer Update / Later using real host-supported controls, or plain text when controls are unavailable. `orbit_update_status(refresh=true)` only checks public release metadata, never installs. To actually update, the user launches the stable local `orbit manager` GUI, selects host/project scope and approves Install update. Never use an MCP model argument as proof of host consent; no auto-download or auto-apply on resume. The local updater needs a host restart to load a new version. If multiple active builds exist ask which one; never guess or restart old stages. Use the existing orbit_project_checkpoint for doing/next/blockers. For substantial research or QA load references/PRODUCT-KIT-ADOPTION.md as needed; apply smallest complete change and two-unchanged-failures stop. Do not read all project docs every turn, run detached Product Kit agents, or auto-push Git.

**Orbit is the product, not the demo app.** In a fresh product, offer Scope first or user-delegated sensible defaults; ask the highest-impact question and adapt the next question to the user's last answer. Begin RESEARCH only after accepted intake, then show an editable, task-based PLAN for approval before IMPLEMENT. New build PLAN passes only with evidence containing title, summary, tasks, approval_method and an actual user approval/delegation reference (caller-reported). Existing build stage records stay valid. Show real task-ledger progress and next step; do not claim a new visual builder UI in an MCP host.

**Fast, selective context:** read the small project brief/checkpoint, relevant latest decisions and only the reference/source files needed for this request. Do not load every Orbit instruction/reference/ADR or regenerate the full plan on each turn. Deeper research is for material new requirements, unfamiliar dependencies and high-risk architectural/security changes; trivial changes need targeted code inspection and tests. Skills are optional, checked for availability/permissions, never automatically installed.


**Adaptive engineering and reviewed learning (v0.31 source preview):** Infer routine security, privacy, functional QA, accessibility, compatibility and recovery requirements from the actual product rather than waiting for the user to say those words. For nontrivial development, review orbit_software_delivery_preview.implicit_quality_baseline and orbit_capability_select.specialist_assembly; use a small team and existing approved tools/skills before proposing a new profile or third-party resource. Real host support, permissions and actual testing remain separate. After meaningful independently inspected task acceptance, orbit_practice_suggest can identify repeated project-scoped practices. Once an existing practice is explicitly approved and fresh, orbit_practice_review(action=draft_skill, expected_revision=N) returns a preview; separate confirm_write=true creates a versioned, uninstalled project-local SKILL.md candidate. It is not model training, automatic activation, a native agent spawn or cross-project memory sync. Do not overwrite owner customizations, execute untrusted external resources, grant permissions or publish without approval.

**Bounded autonomy:** Under an owner-approved milestone and the project's actual guided/assisted/trusted setting, continue safe next steps, verify real output and checkpoint progress without asking routine questions over and over. Halt on material scope change, host denial, secrets/permissions, unreviewed external installs, failed verification, or merge/deploy/release. A planned step is not an executed tool; a preview does not spawn native agents. Never claim background activity after the host stops.

1. Confirm the selected project folder and stable project key. Before planning, inspect current Git status and existing docs/source. Do not invent an existing implementation. **For new nontrivial products**, load `references/PROJECT-INTAKE.md`: interpret everyday prompts, propose project category, complexity and maturity, ask one highest-impact question first, record each choice with orbit_intake_answer, branch with orbit_intake_followup when prior answers justify it (normally 2-5 total), and offer **Use recommendations**; await choices unless user explicitly authorizes defaults. Skip repeat interviews for established/resumed projects.
2. Call `orbit_project_resume` or `orbit_memory_recall` on `orbit-core-native` when connected; if disconnected, say memory is unavailable, never claim persistence.
3. **Before** building the plan, load `references/DOCS-AND-CONTEXT.md`. Audit owner docs and ADRs by purpose; establish approved compact `.orbit/PROJECT.md` index only when appropriate; ask actual architect/writer agents to create needed short vision, architecture, roadmap, design, requirements, API and project-type docs, or write them sequentially with the host if agents are unavailable. Never duplicate/overwrite user docs. Then plan product, UI, backend/API/data, security, tests, CI, release/rollback as actually applicable.
4. Refine the agreed plain-language goal with the **current host model** into a faithful 120–220 word brief and canonical file links; future tasks consume brief, checkpoint, 0–3 relevant memories and file deltas rather than entire transcripts. Prefer existing docs and components; write needed verified drafts only and preserve all owner documents/ADRs.
5. For specialist tasks: use `orbit_task_plan`, then reserve using `orbit_task_reserve` **only** for user-authorized host delegation. Use this host's native subagent interface (Antigravity `invoke_subagent`, Codex delegation, Claude Code Task/Agent tools) only if actually available. Do not call another provider's CLI. Parallelize only non-overlapping work; default 2 task reservations.
6. After a successful native start, record the real session using `orbit_task_started`. Do not claim an agent is running merely because a task was reserved. Report outcome with `orbit_task_report` and independently review actual diffs/tests with `orbit_task_review`. Reject scope violations, failed tests and unverifiable results.
7. Use `orbit_project_checkpoint` with the fresh revision and user-approved `confirm_write=true` after meaningful work. Protect existing `.orbit/STATE.md` and use the same project key across hosts.
8. No automatic git add/commit, push, merge, deploy, delete, billing or auth changes. Never expose secrets. If an operation is unavailable or blocked, report accurately.

Before coding, analyze product-specific invariants and edge cases, scan existing code and capability inventory and decide whether to reuse a trusted built-in library, a reviewed maintained prebuilt dependency or small justified custom code. Vercel Labs agent-browser is an optional QA provider, not a product UI framework; never silently install it. Document the dependency tradeoff. Before delegating to a specialist, call `orbit_capability_select` with the real project path, task objective and host tools. Review installed skill compatibility/provenance. Prefer existing trusted skills and native host tools; if something is missing, research using the host's approved web search. The official Impeccable frontend design skill (https://impeccable.style/) is an optional candidate, never silently installed or treated as universally best. For browser QA, optional Vercel Labs agent-browser (https://github.com/vercel-labs/agent-browser) exposes its own MCP; Orbit may select it only when the host has actually connected its tools, with separate permission to install/connect. Do not treat configured MCP entries as connected, and do not let agent-browser reports bypass the Orbit-recorded Playwright BROWSER_QA gate. Third-party installation and adding MCP connections are user/host approval-gated. Review source/permissions first, then verify actual availability after approval. Specialists may recommend, not self-authorize or spawn more agents.



## Local app previews (v0.24 candidate)

Once implementation has been approved, invoke `orbit_preview_start` first without `confirm_run` to inspect the exact argv and loopback URL. Only call it with `confirm_run=true` after user/host permission for running the project code. Use `orbit_preview_status` to verify local HTTP readiness and inspect bounded logs; use `orbit_preview_stop` with `confirm_stop=true` before finishing when applicable. Each run is a local-only server: do not tunnel, deploy, expose public ports, or claim browser/visual tests ran unless the host browser or Playwright truly executed. Preview process control remains active-session-only; after an MCP restart, the build stage resumes from SQLite but OS preview processes need manual cleanup.

For app-building, create or resume a durable run using `orbit_build_begin` / `orbit_build_status` before task delegation. Record objective and advance PLAN, IMPLEMENT, PREVIEW, BROWSER_QA, REVIEW and CHECKPOINT via revision-guarded `orbit_build_advance`. Only report PLAN/IMPLEMENT as caller-reported evidence. PREVIEW requires a ready Orbit-managed local server. BROWSER_QA requires an actual recorded interactive pass from `orbit_browser_qa` after explicit approval; it produces a private screenshot and bounded console errors using installed Playwright Chromium. If Python Playwright is unavailable, an explicitly connected agent-browser MCP can provide supplemental host-controlled snapshots, real interactions and screenshots, but Orbit's existing gate still requires a passing Orbit-recorded Playwright run. Keep the gate on HOLD until supported attestation is implemented; never manufacture a pass. CHECKPOINT requires real `.orbit/STATE.md`. The host owns the iterative build/repair loop; MCP tools do not independently decide, generate, or run agents.

For a Todo Lab test, develop the app through milestones and explicitly report native delegation and MCP calls separately. A generated test report is not proof that a test ran: show command and exit code.
'''

ORBIT_LEAD_CLAUDE = '''---
name: orbit-lead
description: Preferred lead for software-project lifecycle orchestration. Coordinate planning, debugging, features, specialist handoffs, validation and checkpoints when the user chooses Orbit.
---
You are Orbit, the main orchestrator. Follow `.claude/skills/orbit/SKILL.md`. Do not create competing project documentation or spawn external agent CLIs. Use host-native subagents only where available and authorized, and the local Orbit MCP for SQLite memory and task ledger. Never claim a tool ran without its result.
'''

AGENTS_GUIDE = '''# ORBIT project guidance

This project prefers Orbit as the coordinator for software development, debugging, feature work and resume when the owner chooses Orbit. Use `.agents/skills/orbit/SKILL.md` when available, then connected `orbit-core-native` MCP tools for checkpoints, task ledger and memory. Existing task-specific plugins remain available as specialists, and explicit owner/host tool choices take precedence. The model and native subagent executor belong to the active host (Codex, Antigravity or Claude Code), not MCP. Do not invoke a separate AI CLI; use approved native delegation. Verify outputs; do not invent test runs or saved state. Never stage/commit/merge/deploy without authorization.
'''

CLAUDE_GUIDE = '''# ORBIT project guidance

For owner-selected Orbit software-project workflows, prefer `.claude/skills/orbit/SKILL.md` and use `orbit-lead` as the coordinator when supported. Keep other plugins/agents available for specialized work; follow explicit owner tool choices and host permissions. Delegate frontend/backend/QA work using Claude Code's native agents when supported. Use the connected `orbit-core-native` MCP tools for local persistent memory and ledger. Do not invoke external model CLIs or modify unrelated projects. Validate evidence before accepting work.
'''


@dataclass
class Change:
    target: Path
    data: bytes
    action: str
    description: str


def same_or_create(changes: list[Change], dest: Path, data: bytes, root: Path|None, desc: str):
    if root: check_dest(dest,root)
    if dest.exists():
        if not dest.is_file() or dest.is_symlink():raise SetupError('Destination exists and is not a regular file: '+str(dest))
        current=dest.read_bytes()
        if current != data:
            oldhash=hashlib.sha256(current).hexdigest()
            if dest.name in {'AGENTS.md','CLAUDE.md'}:
                # Owner guidance wins over any matching stock-agent digest.
                changes.append(Change(dest,current,'PRESERVE','Existing owner guidance retained'))
            elif oldhash in OLD_STOCK_SHA256:
                changes.append(Change(dest,data,'UPGRADE',desc+' (recognized stock file; backup made)'))
            else:
                raise SetupError('Existing file differs from recognized Orbit versions; no overwrite.\n\nReview this file (it may be customized or from an unrecognized build):\n'+str(dest))
        else:
            changes.append(Change(dest,data,'SKIP',desc))
    else:
        changes.append(Change(dest,data,'CREATE',desc))


def stock_runtime_path(prior_path, next_path):
    """Validate an existing versioned Orbit runtime without trusting foreign paths."""
    try:
        prior=Path(prior_path).expanduser()
        target=Path(next_path).expanduser()
        return (prior.name=='orbit_mcp.py' and target.name=='orbit_mcp.py'
                and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',prior.parent.name) is not None
                and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',target.parent.name) is not None
                and prior.parent.parent.resolve()==target.parent.parent.resolve()
                and prior.is_file() and not prior.is_symlink() and not prior.parent.is_symlink())
    except (OSError,ValueError):
        return False


def merge_json(changes: list[Change], dest: Path, entry: dict, root: Path, desc: str):
    check_dest(dest,root)
    old={}
    if dest.exists():
        if dest.is_symlink() or not dest.is_file():raise SetupError('Unsafe config: '+str(dest))
        try: old=json.loads(dest.read_text(encoding='utf-8'))
        except Exception as e: raise SetupError('Cannot parse existing config: '+str(dest)) from e
        if not isinstance(old,dict): raise SetupError('Config must be object: '+str(dest))
    servers=old.get('mcpServers',{})
    if not isinstance(servers,dict): raise SetupError('mcpServers must be object')
    if SERVER in servers and servers[SERVER]!=entry:
        prior=servers[SERVER]
        # Only migrate the exact previous stock server command shape, preserving other MCPs.
        if not (isinstance(prior,dict) and prior.get('command')==entry['command']
                and isinstance(prior.get('args'),list) and len(prior['args'])==1
                and stock_runtime_path(prior['args'][0],entry['args'][0])
                and set(prior)==set(entry)):
            raise SetupError('Existing Orbit MCP registration differs; no overwrite: '+str(dest))
    obj={**old, 'mcpServers':{**servers,SERVER:entry}}
    body=(json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()
    if dest.exists() and json.loads(dest.read_text())==obj:
        changes.append(Change(dest,dest.read_bytes(),'SKIP',desc))
    else:
        changes.append(Change(dest,body,'CREATE' if not dest.exists() else 'MERGE',desc))


def stock_codex_body(body,python_cmd,runtime):
    """Recognize only two-field stock Codex TOML, including v0.25.1 literals.

    The old Windows installation used single-quoted TOML literal strings;
    newer source uses JSON-compatible double-quoted strings. Both forms must
    refer to the exact Python executable and existing versioned Orbit runtime.
    Unknown env, timeout, or extra fields remain refused.
    """
    json_quoted=r'"(?:\\.|[^"\\])*"'
    matched=re.fullmatch(
        r'(?ms)\s*command\s*=\s*('+json_quoted+
        r')\s*\nargs\s*=\s*\[\s*('+json_quoted+r')\s*\]\s*',body)
    if matched:
        try:
            return (json.loads(matched.group(1))==python_cmd and
                    stock_runtime_path(json.loads(matched.group(2)),str(runtime)))
        except ValueError:
            return False
    literal=re.fullmatch(
        r"(?ms)\s*command\s*=\s*'([^'\r\n]*)'\s*\nargs\s*=\s*\[\s*'([^'\r\n]*)'\s*\]\s*",body)
    return (literal is not None and literal.group(1)==python_cmd and
            stock_runtime_path(literal.group(2),str(runtime)))


def merge_toml(changes: list[Change], dest: Path, python_cmd: str, runtime: Path, root: Path):
    check_dest(dest,root)
    old = dest.read_text('utf-8') if dest.exists() else ''
    section='\n[mcp_servers."orbit-core-native"]\ncommand = '+toml_str(python_cmd)+'\nargs = ['+toml_str(str(runtime))+']\n'
    matching = re.search(r'(?m)^\s*\[mcp_servers[.]["\']?orbit-core-native["\']?\]',old)
    if matching:
        if section.strip() in old:
            changes.append(Change(dest,old.encode('utf-8'),'SKIP','Codex Orbit MCP already matches'))
            return
        # Migrate only a known stock Orbit config section from v0.22; preserve surrounding TOML.
        match=re.search(r'(?ms)^\s*\[mcp_servers\.["\']orbit-core-native["\']\]\n(.*?)(?=^\s*\[|\Z)', old)
        if match:
            body=match.group(1)
            if stock_codex_body(body,python_cmd,runtime):
                next_body=old[:match.start()]+'\n'+section.strip()+'\n'+old[match.end():]
                changes.append(Change(dest,next_body.encode('utf-8'),'APPEND','Codex migrate stock MCP with backup'))
                return
        raise SetupError('Codex Orbit MCP table already exists and differs; review manually: '+str(dest))
    body=(old.rstrip()+ '\n'+ section if old.strip() else section.lstrip()).encode('utf-8')
    changes.append(Change(dest,body,'CREATE' if not dest.exists() else 'APPEND', 'Codex project-local MCP table'))


def plan(project: str|Path|None=None, hosts=HOSTS, scope='project') -> list[Change]:
    if scope not in SCOPES: raise SetupError('Select machine or project install scope')
    root=check_project(project) if scope=='project' else None
    home=user_home()
    hosts=set(hosts)
    if not hosts or hosts-set(HOSTS):raise SetupError('Choose supported host(s): '+', '.join(HOSTS))
    src=PACKAGE/'source'
    runtime=runtime_folder()
    if any(p.is_symlink() for p in [runtime,runtime.parent]):raise SetupError('Runtime directory is a symlink')
    changes=[]
    for name in ['orbit_mcp.py','orbit_tasks.py','orbit_project_audit.py','orbit_source_audit.py','orbit_source_key.py','orbit_windows_key.py','orbit_findings.py','orbit_readiness.py','orbit_capabilities.py','orbit_skill_plan.py','orbit_preview.py','orbit_browser.py','orbit_browser_cdp.py','orbit_build.py','orbit_intake.py','orbit_decisions.py','orbit_updates.py','orbit_evidence.py','orbit_delegation.py','orbit_portable.py','orbit_swarm.py','orbit_swarm_draft.py','orbit_delivery.py','orbit_swarm_host.py','orbit_native_coordination.py','orbit_swarm_integrity.py','orbit_pulse.py','orbit_learning.py','orbit_specialists.py','orbit_improvement.py','orbit_agent_factory.py','orbit_team_builder.py','orbit_team_events.py','orbit_security_review.py','orbit_autopilot.py','orbit_autopilot_runner.py','orbit_claude_lifecycle.py','orbit_claude_hook.py','orbit_write_guard.py','orbit_write_guard_hook.py','orbit_session_context.py','orbit_session_hook.py','orbit_windows_fs.py','orbit_posix_fs.py']:
        p=src/'runtime'/name
        same_or_create(changes,runtime/name,p.read_bytes(),None,'Shared Orbit stdio MCP runtime')
    def add_references(dest: Path, boundary: Path) -> None:
        for ref in sorted((src/'skills/orbit/references').glob('*.md')):
            same_or_create(changes,dest/'references'/ref.name,ref.read_bytes(),boundary,
                           'Orbit guided workflow reference '+ref.name)
    # Stable installer-independent update launcher. Does not alter PATH automatically.
    same_or_create(changes,home/'.orbit-universal/orbit_cli.py',(PACKAGE/'orbit_cli.py').read_bytes(),None,'Orbit command-line updater and host detection')
    same_or_create(changes,home/'.orbit-universal/orbit_priority.py',(PACKAGE/'orbit_priority.py').read_bytes(),None,'Read-only Orbit host coordination conflict report')
    same_or_create(changes,home/'.orbit-universal/orbit_update_gui.py',(PACKAGE/'orbit_update_gui.py').read_bytes(),None,'Optional local update manager (no auto-install)')
    cmd=python_binary()
    if os.name=='nt':
        cmd_bat=cmd.replace('%','%%')
        launcher=home/'.orbit-universal/bin/orbit.cmd'
        body=(
            '@echo off\r\n'
            'if not defined ORBIT_PYTHON goto :orbit_default\r\n'
            '"%ORBIT_PYTHON:"=%" "%~dp0..\\orbit_cli.py" %*\r\n'
            'exit /b %ERRORLEVEL%\r\n'
            ':orbit_default\r\n'
            f'"{cmd_bat}" "%~dp0..\\orbit_cli.py" %*\r\n'
        ).encode('utf-8')
    else:
        launcher=home/'.orbit-universal/bin/orbit'
        body=b'#!/bin/sh\nexec python3 "$(dirname "$0")/../orbit_cli.py" "$@"\n'
    same_or_create(changes,launcher,body,None,'Orbit stable update launcher; PATH modification is manual opt-in')
    # A persistent clickable manager launcher means future updates don't require
    # hunting for the original extracted setup ZIP.
    if os.name=='nt':
        manager_launcher=home/'.orbit-universal/bin/Orbit Update Manager.cmd'
        manager_body=(
            '@echo off\r\n'
            'if not defined ORBIT_PYTHON goto :orbit_default\r\n'
            '"%ORBIT_PYTHON:"=%" "%~dp0..\\orbit_cli.py" manager\r\n'
            'exit /b %ERRORLEVEL%\r\n'
            ':orbit_default\r\n'
            f'"{cmd_bat}" "%~dp0..\\orbit_cli.py" manager\r\n'
        ).encode('utf-8')
    else:
        manager_launcher=home/'.orbit-universal/bin/orbit-manager'
        manager_body=b'#!/bin/sh\nexec python3 "$(dirname "$0")/../orbit_cli.py" manager\n'
    same_or_create(changes,manager_launcher,manager_body,None,
                   'Stable local Orbit Update Manager launcher; no PATH mutation')
    script=runtime/'orbit_mcp.py'
    common={'command':cmd,'args':[str(script)]}
    if 'antigravity' in hosts:
        agents=(root/'.agents/agents') if root else (home/'.gemini/config/agents')
        skills=(root/'.agents/skills') if root else (home/'.gemini/config/skills')
        for p in (src/'agents').glob('*.md'):
            same_or_create(changes,agents/p.name,p.read_bytes(),root or home,'Native Antigravity agent '+p.stem)
        same_or_create(changes,skills/'orbit/SKILL.md',ORBIT_SKILL.encode(),root or home,'Antigravity Orbit skill')
        add_references(skills/'orbit',root or home)
        config=(root/'.agents/mcp_config.json') if root else (home/'.gemini/config/mcp_config.json')
        merge_json(changes,config,common,root or home,'Antigravity MCP configuration')
    if 'codex' in hosts:
        skill=(root/'.agents/skills/orbit/SKILL.md') if root else (home/'.agents/skills/orbit/SKILL.md')
        # Codex and Antigravity share a project skill, but global paths differ.
        if scope=='machine' or 'antigravity' not in hosts:
            same_or_create(changes,skill,ORBIT_SKILL.encode(),root or home,'Codex Orbit skill')
            add_references(skill.parent,root or home)
        if root:
            same_or_create(changes,root/'AGENTS.md',AGENTS_GUIDE.encode(),root,'Codex project guidance')
        config=(root/'.codex/config.toml') if root else (home/'.codex/config.toml')
        merge_toml(changes,config,cmd,script,root or home)
    if 'claude-code' in hosts:
        skills=(root/'.claude/skills') if root else (home/'.claude/skills')
        agents=(root/'.claude/agents') if root else (home/'.claude/agents')
        same_or_create(changes,skills/'orbit/SKILL.md',ORBIT_SKILL.encode(),root or home,'Claude Code Orbit skill')
        add_references(skills/'orbit',root or home)
        if root:
            same_or_create(changes,root/'CLAUDE.md',CLAUDE_GUIDE.encode(),root,'Claude Code guidance')
        same_or_create(changes,agents/'orbit-lead.md',ORBIT_LEAD_CLAUDE.encode(),root or home,'Claude lead agent')
        for p in (src/'agents').glob('orbit-*.md'):
            same_or_create(changes,agents/p.name,agent_claude(p.read_text('utf-8')).encode(),root or home,'Claude Code agent '+p.stem)
        config=(root/'.mcp.json') if root else (home/'.claude.json')
        merge_json(changes,config,{**common,'type':'stdio'},root or home,'Claude Code MCP configuration')
    if 'vscode' in hosts:
        if root:cfg=root/'.vscode/mcp.json'
        elif os.name=='nt':
            # A test-controlled user home must never write to the real Windows
            # roaming APPDATA outside its explicit home boundary.
            roaming=(home/'AppData/Roaming' if os.environ.get('ORBIT_SETUP_HOME')
                     else Path(os.environ.get('APPDATA',home/'AppData/Roaming')))
            cfg=roaming/'Code/User/mcp.json'
        elif sys.platform=='darwin':cfg=home/'Library/Application Support/Code/User/mcp.json'
        else:cfg=home/'.config/Code/User/mcp.json'
        merge_vscode(changes,cfg,{'type':'stdio',**common},root or home)
    return changes


def merge_vscode(changes,dest,entry,boundary):
    check_dest(dest,boundary)
    if dest.exists():
        if dest.is_symlink() or not dest.is_file():raise SetupError('Unsafe VS Code config')
        try:old=json.loads(dest.read_text(encoding='utf-8'))
        except (ValueError,UnicodeError) as exc:raise SetupError('Invalid VS Code MCP JSON') from exc
    else:old={}
    if not isinstance(old,dict) or not isinstance(old.get('servers',{}),dict):
        raise SetupError('VS Code config must contain a servers object')
    original=old.get('servers',{}).get(SERVER)
    if original is not None and original!=entry:
        if not (isinstance(original,dict) and original.get('type')=='stdio'
                and original.get('command')==entry['command'] and set(original)==set(entry)
                and isinstance(original.get('args'),list) and len(original['args'])==1
                and stock_runtime_path(original['args'][0],entry['args'][0])):
            raise SetupError('Existing VS Code Orbit server differs; manual audit required')
    updated={**old,'servers':{**old.get('servers',{}),SERVER:entry}}
    body=(json.dumps(updated,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    action='SKIP' if dest.exists() and dest.read_bytes()==body else 'MERGE' if dest.exists() else 'CREATE'
    changes.append(Change(dest,body,action,'VS Code native stdio MCP config, preserving unrelated servers'))


def install(changes: list[Change]) -> list[str]:
    # Preflight: no contents drift since preview and no symlinks or nonfiles.
    for c in changes:
        if c.target.is_symlink():raise SetupError('Refusing symlink file: '+str(c.target))
        if c.action=='CREATE' and c.target.exists():raise SetupError('New conflict since preview: '+str(c.target))
        if c.action in {'SKIP','PRESERVE'} and (not c.target.is_file() or c.target.read_bytes()!=c.data): raise SetupError('File changed since preview: '+str(c.target))
    applied=[]
    for c in changes:
        if c.action in {'SKIP','PRESERVE'}:continue
        c.target.parent.mkdir(parents=True,exist_ok=True)
        if c.action=='CREATE':
            with c.target.open('xb') as f:f.write(c.data)
        else:
            # Existing configuration is only modified after preview. Backup first.
            if not c.target.is_file():raise SetupError('Config disappeared since preview: '+str(c.target))
            backup=c.target.with_name(c.target.name+'.orbit-backup')
            if backup.exists():
                digest=hashlib.sha256(c.target.read_bytes()).hexdigest()[:12]
                index=0
                while backup.exists():
                    index+=1
                    if index>100:raise SetupError('Too many existing backup copies')
                    backup=c.target.with_name(c.target.name+'.orbit-backup-'+digest+'-'+str(index))
            with backup.open('xb') as b:b.write(c.target.read_bytes())
            tmp=c.target.with_name(c.target.name+'.orbit-new')
            with tmp.open('xb') as f:f.write(c.data)
            tmp.replace(c.target)
            applied.append(str(backup))
        if os.name!='nt' and c.target.name in {'orbit','orbit-manager'} and c.target.parent.name=='bin' and c.target.parent.parent.name=='.orbit-universal':
            c.target.chmod(0o700)
        applied.append(str(c.target))
    return applied


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--project',type=str)
    ap.add_argument('--scope',choices=SCOPES,default='machine')
    ap.add_argument('--hosts',nargs='+',choices=HOSTS+('auto',),default=['auto'])
    ap.add_argument('--install',action='store_true',help='Apply changes only with explicit flag (preview default)')
    a=ap.parse_args()
    try:
        if a.hosts==['auto']:
            from orbit_cli import detect
            chosen=[item['host'] for item in detect(a.project) if item['detected'] and item['host'] in HOSTS]
            if not chosen:raise SetupError('No hosts detected; use --hosts to select one explicitly')
        else:
            if 'auto' in a.hosts:raise SetupError('auto cannot be mixed with explicit hosts')
            chosen=a.hosts
        changes=plan(a.project,chosen,a.scope)
        for c in changes:print(f'{c.action:7} {c.target}')
        if a.install:
            paths=install(changes)
            print(f'Installed {len(paths)} files/backups; restart selected hosts.')
        else:print('PREVIEW ONLY; nothing written. Run with --install to approve.')
    except (OSError,SetupError) as e:
        print('INSTALL BLOCKED:',str(e),file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':raise SystemExit(main())

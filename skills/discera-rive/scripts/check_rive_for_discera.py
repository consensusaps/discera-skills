#!/usr/bin/env python3
"""Check a Rive CLI project against what Discera needs, before you publish and upload it.

Runs the Rive CLI against a project folder (the one holding rive.yaml) and reports:

- whether it compiles and what Discera's upload form will detect in it;
- for a game, whether the five game-data properties exist with the right kinds;
- whether it uses anything Discera's Rive runtime cannot play or its upload refuses;
- with --play, whether the game follows the round rules when it is actually played.

Needs Python 3.8+ and the Rive CLI (https://rive.app/docs/cli/getting-started).
Nothing is uploaded and no Rive login is needed. Exit code 0 means no FAIL lines.

Examples:
  python3 check_rive_for_discera.py my-game --play tap@Tap tap@Tap tap@Done
  python3 check_rive_for_discera.py my-loop --kind animation
  python3 check_rive_for_discera.py my-game --riv my-game/build/my-game.riv
  python3 check_rive_for_discera.py --explain-type 207
"""

import argparse
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

LIMITS = json.loads((Path(__file__).resolve().parent / "discera_rive_limits.json").read_text())
PHASES = LIMITS["phases"]
ROLES = LIMITS["roles"]
STANDARD_NAMES = {role: role for role in ROLES}
KIND_BY_TYPE = {
    "ViewModelPropertyNumber": "number",
    "ViewModelPropertyBoolean": "boolean",
    "ViewModelPropertyEnumCustom": "enum",
    "ViewModelPropertyEnumSystem": "enum",
    "ViewModelPropertyEnum": "enum",
}
# Roles the web runtime's accessibility overlay turns into keyboard-operable controls.
OPERABLE_ROLES = {"button", "link", "checkbox", "switchControl", "slider", "tab", "radioButton"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
SEMANTIC_ACTIONS = ("tap", "increase", "decrease")
POINTER_KINDS = ("click", "down", "up", "move", "exit", "drag", "wheel", "trackpad")


class Report:
    def __init__(self):
        self.lines = []
        # Set when the game is finished before anyone plays; later checks would only echo that.
        self.starts_finished = False

    def add(self, level, message, fix=None):
        self.lines.append({"level": level, "message": message, "fix": fix})

    def ok(self, message):
        self.add("PASS", message)

    def fail(self, message, fix=None):
        self.add("FAIL", message, fix)

    def warn(self, message, fix=None):
        self.add("WARN", message, fix)

    def info(self, message):
        self.add("INFO", message)

    @property
    def failed(self):
        return any(line["level"] == "FAIL" for line in self.lines)

    def print(self):
        for line in self.lines:
            print(f'{line["level"]:<5} {line["message"]}')
            if line["fix"]:
                print(f'      -> {line["fix"]}')


class Rive:
    """Runs the Rive CLI. Set RIVE_CLI, or pass --rive, when it is not on PATH."""

    def __init__(self, binary):
        self.binary = binary
        self.version = None

    def run(self, *args, timeout=120):
        env = dict(os.environ, RIVE_NO_TUI="1")
        try:
            done = subprocess.run(
                [self.binary, *args],
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
                check=False,
            )
        except FileNotFoundError:
            return 127, "", f"{self.binary}: not found"
        except subprocess.TimeoutExpired:
            return 124, "", f"timed out after {timeout}s"
        return done.returncode, done.stdout, done.stderr

    def json(self, *args):
        """Runs a command that prints one JSON document on stdout."""
        code, out, err = self.run(*args)
        start = out.find("{")
        if start < 0:
            start = out.find("[")
        if start < 0:
            return code, None, (err or out).strip()
        try:
            return code, json.loads(out[start:]), err.strip()
        except ValueError:
            return code, None, (err or out).strip()


def is_valid_name(name):
    return isinstance(name, str) and name.strip() != "" and len(name) <= LIMITS["maxNameLength"]


def walk(node):
    """Every object under an inspect node, the node included."""
    yield node
    for child in node.get("children", []) or []:
        if isinstance(child, dict):
            yield from walk(child)


def read_scene(inspect):
    """The parts of `rive inspect --json` that Discera's upload form looks at."""
    enums = {}
    for root in inspect.get("roots", []):
        if root.get("type", "").startswith("DataEnum"):
            enums[root.get("id")] = [
                child.get("key") for child in root.get("children", []) if child.get("type") == "DataEnumValue"
            ]
    view_models = []
    for root in inspect.get("roots", []):
        if root.get("type") != "ViewModel":
            continue
        properties = []
        for child in root.get("children", []):
            kind = KIND_BY_TYPE.get(child.get("type"))
            if child.get("type", "").startswith("ViewModelProperty"):
                properties.append(
                    {
                        "name": child.get("name"),
                        "kind": kind or "other",
                        "enumValues": enums.get(child.get("enumId")) if kind == "enum" else None,
                    }
                )
        view_models.append(
            {
                "id": root.get("id"),
                "name": root.get("name"),
                "properties": properties,
                "hasDefaultInstance": any(
                    child.get("type") == "ViewModelInstance" for child in root.get("children", [])
                ),
            }
        )
    artboards = []
    for artboard in inspect.get("artboards", []):
        machines = [
            {"id": child.get("id"), "name": child.get("name")}
            for child in artboard.get("children", [])
            if child.get("type") == "StateMachine"
        ]
        artboards.append(
            {
                "id": artboard.get("id"),
                "name": artboard.get("name"),
                "width": artboard.get("width"),
                "height": artboard.get("height"),
                "viewModelId": artboard.get("viewModelId"),
                "defaultStateMachineId": artboard.get("defaultStateMachineId"),
                "stateMachines": machines,
            }
        )
    return {"artboards": artboards, "viewModels": view_models}


def default_selection(scene):
    """What the upload form selects by itself: only choices that are unambiguous."""
    playable = [artboard for artboard in scene["artboards"] if artboard["stateMachines"]]
    artboard = playable[0] if len(playable) == 1 else None
    machines = artboard["stateMachines"] if artboard else []
    models = [model for model in scene["viewModels"] if model["hasDefaultInstance"]]
    return {
        "artboard": artboard["name"] if artboard else None,
        "stateMachine": machines[0]["name"] if len(machines) == 1 else None,
        "viewModel": models[0]["name"] if len(models) == 1 else None,
    }


def default_bindings(model):
    """The form's own mapping: the standard name first, else the only property of that kind."""
    bindings, used = {}, set()
    for role, definition in ROLES.items():
        candidates = [
            prop
            for prop in (model["properties"] if model else [])
            if prop["kind"] == definition["kind"] and prop["name"] not in used
        ]
        chosen = next((prop for prop in candidates if prop["name"] == STANDARD_NAMES[role]), None)
        if chosen is None and len(candidates) == 1:
            chosen = candidates[0]
        if chosen is not None:
            bindings[role] = chosen["name"]
            used.add(chosen["name"])
    return bindings


def has_phase_enum(model):
    return any(
        prop["kind"] == "enum" and all(value in (prop["enumValues"] or []) for value in PHASES)
        for prop in (model["properties"] if model else [])
    )


def image_size(path):
    """Width and height from the file header, or None when it is not a readable PNG, JPEG or WebP."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
        chunk = data[12:16]
        if chunk == b"VP8X":
            width = 1 + int.from_bytes(data[24:27], "little")
            height = 1 + int.from_bytes(data[27:30], "little")
            return width, height
        if chunk == b"VP8 ":
            width, height = struct.unpack("<HH", data[26:30])
            return width & 0x3FFF, height & 0x3FFF
        if chunk == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        return None
    if data[:2] == b"\xff\xd8":
        offset = 2
        while offset + 9 < len(data):
            if data[offset] != 0xFF:
                offset += 1
                continue
            marker = data[offset + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                height, width = struct.unpack(">HH", data[offset + 5 : offset + 9])
                return width, height
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                offset += 2
                continue
            offset += 2 + struct.unpack(">H", data[offset + 2 : offset + 4])[0]
    return None


def read_yaml_value(text, key):
    """A top-level scalar from rive.yaml. The file is flat enough not to need a YAML parser."""
    match = re.search(rf"(?m)^{re.escape(key)}:[ \t]*([^#\n]*)", text)
    return match.group(1).strip().strip("\"'") if match else None


def output_dir(project, yaml_text):
    match = re.search(r"(?m)^output:[ \t]*\n(?:[ \t]+.*\n)*?[ \t]+dir:[ \t]*([^#\n]+)", yaml_text + "\n")
    return project / (match.group(1).strip().strip("\"'") if match else "build")


def project_files(project, out_dir):
    for path in sorted(project.rglob("*")):
        relative = path.relative_to(project)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if out_dir in path.parents or path == out_dir or not path.is_file():
            continue
        yield path


def type_keys(rive, names):
    """Type name -> numeric type key, from `rive schema`, cached per CLI version."""
    cache_path = Path(tempfile.gettempdir()) / f"discera-rive-type-keys-{rive.version or 'unknown'}.json"
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    for name in names:
        if name in cache:
            continue
        _, described, _ = rive.json("schema", name, "--json")
        if isinstance(described, dict) and isinstance(described.get("typeKey"), int):
            cache[name] = described["typeKey"]
    try:
        cache_path.write_text(json.dumps(cache))
    except OSError:
        pass
    return cache


def explain_type(rive, key):
    code, names, err = rive.json("schema", "--list", "--json")
    if not isinstance(names, list):
        print(f"Could not list Rive types: {err or code}")
        return 1
    keys = type_keys(rive, names)
    matches = sorted(name for name, value in keys.items() if value == key)
    if not matches:
        print(f"No Rive type has key {key} in this CLI version.")
        return 1
    print(f"Object type {key} is {', '.join(matches)}.")
    if str(key) in LIMITS["refusedObjectTypeKeys"]:
        print(f"Discera refuses it. Remove every {matches[0]} from the project, then check again.")
    elif key in LIMITS["objectTypeKeys"]:
        print(f"Discera's Rive runtime ({LIMITS['riveWebRuntime']}) can play it.")
    elif key in LIMITS["editorOnlyObjectTypeKeys"]:
        print("It is an editor-side helper that Rive leaves out of a published .riv, so it cannot be why an upload failed.")
    else:
        print(
            f"It is newer than the Rive runtime Discera plays ({LIMITS['riveWebRuntime']}). "
            f"Remove every {matches[0]} from the project, then check again."
        )
    print(f"Look it up with: rive schema {matches[0]}")
    return 0


def parse_steps(tokens):
    """--play tokens -> CLI flags. Each interaction is followed by two frames, which the runtime needs."""
    steps = []
    for token in tokens:
        if token.startswith("wait:"):
            steps.append(("advance", token[5:]))
        elif token.startswith("set:"):
            name = token[4:].split("=", 1)[0]
            steps.append(("data", token[4:], name))
        elif "@" in token and token.split("@", 1)[0] in SEMANTIC_ACTIONS:
            steps.append(("semantic", token))
        elif "@" in token and token.split("@", 1)[0] in POINTER_KINDS:
            steps.append(("pointer", token))
        else:
            raise ValueError(
                f"Cannot read step {token!r}. Use tap@Label, click@x,y, drag@x1,y1>x2,y2, wait:30, wait:1s, or set:name=value."
            )
    return steps


def step_flags(steps, centers=None):
    """CLI flags for the steps. With `centers`, semantic taps become pointer clicks at those points."""
    flags = []
    for step in steps:
        if step[0] == "advance":
            flags.append(f"--advance={step[1]}")
            continue
        if step[0] == "data":
            flags += [f"--data={step[1]}", "--advance=2"]
            continue
        if step[0] == "semantic" and centers is not None:
            label = step[1].split("@", 1)[1]
            if label not in centers:
                continue
            flags += [f"--pointer=click@{centers[label]}", "--advance=2"]
            continue
        flag = "--semantic-action" if step[0] == "semantic" else "--pointer"
        flags += [f"{flag}={step[1]}", "--advance=2"]
    return flags


def dump(rive, project, artboard, flags):
    """Runs the scene headless and returns {property: value} for the bound view model."""
    code, data, err = rive.json(str(project), "--quiet", f"--artboard={artboard}", "--data-dump=-", *flags)
    if code != 0:
        # The CLI still prints the data when it refuses a step, so the exit code decides.
        # --quiet hides the reason, so ask again without it.
        _, _, loud = rive.run(str(project), f"--artboard={artboard}", "--data-dump=-", *flags)
        return None, last_line(loud) or last_line(err) or f"exit code {code}"
    if not isinstance(data, dict) or not isinstance(data.get("viewModel"), dict):
        return None, last_line(err) or "the artboard has no view model bound"
    return {prop["path"]: prop.get("value") for prop in data["viewModel"].get("properties", [])}, None


def last_line(text):
    """The CLI's last log line, without its timestamp and renderer chatter."""
    lines = []
    for line in (text or "").splitlines():
        line = re.sub(r"^\[\d\d:\d\d:\d\d\.\d+\]\s+rive\s+", "", line.strip())
        if line and not line.startswith(("[egl]", "rive: no interlock")):
            lines.append(line)
    return lines[-1] if lines else ""


def semantic_centers(rive, project, artboard, flags):
    """label -> 'x,y' at the middle of every operable control in the accessibility tree."""
    code, tree, err = rive.json(str(project), "--quiet", f"--artboard={artboard}", "--semantics=-", *flags)
    if not isinstance(tree, dict):
        return None, (err or f"exit code {code}").strip()
    centers = {}
    for root in tree.get("roots", []):
        for node in walk(root):
            if node.get("role") in OPERABLE_ROLES and node.get("label"):
                bounds = node.get("bounds", {})
                x = bounds.get("x", 0) + bounds.get("width", 0) / 2
                y = bounds.get("y", 0) + bounds.get("height", 0) / 2
                centers[node["label"]] = f"{x:g},{y:g}"
    return centers, None


# Names Rive puts into a file it publishes with its splash screen.
SPLASH_SCREEN_MARKERS = (b"RiveCLIBootUp", b"NuRiveWordmark", b"NuRiveBrandmark")


def check_riv(report, path, result):
    try:
        data = path.read_bytes()
    except OSError as error:
        report.fail(f"Cannot read {path}: {error}")
        return
    megabytes = len(data) / (1024 * 1024)
    size = f"{megabytes:.2f} MB" if megabytes >= 0.1 else f"{len(data) / 1024:.1f} KB"
    if len(data) > LIMITS["maxFileBytes"]:
        report.fail(
            f"{path.name} is {size}. Discera accepts at most 5 MB.",
            "Shrink or remove embedded images, fonts and audio, then publish again.",
        )
    else:
        report.ok(f"{path.name} is {size}, within the 5 MB upload limit.")
    if data[:4] != b"RIVE":
        report.fail(f"{path.name} is not a Rive runtime file.", "Upload the .riv from the build folder, not a .rev or .rml.")
        return
    major = data[4] if len(data) > 4 else None
    if major != LIMITS["formatMajorVersion"]:
        report.fail(f"{path.name} uses Rive format version {major}. Discera plays version {LIMITS['formatMajorVersion']}.")
    else:
        report.ok(f"{path.name} is a Rive runtime file in format version {major}.")
    if any(marker in data for marker in SPLASH_SCREEN_MARKERS):
        selection = (result or {}).get("selection") or {}
        choices = [f'Artboard "{selection.get("artboard")}"', f'State machine "{selection.get("stateMachine")}"']
        if (result or {}).get("kind") == "game":
            choices = ["How it plays: Game", *choices, f'View model "{selection.get("viewModel")}"']
            after = "The game data then connects by itself."
        else:
            choices = ["How it plays: Animation", *choices, "View model: Not selected"]
            after = ""
        report.warn(
            f"{path.name} carries Rive's splash screen. Rive added artboards and a view model of its own, so Discera's form cannot select the scene by itself and opens the file as an Animation.",
            f"Tell the host to choose, in this order: {'; '.join(choices)}. {after} A Rive Workspace on the Cadet plan or higher publishes without the splash screen.".replace("  ", " "),
        )


def check_project(args, rive, report):
    project = Path(args.project).resolve()
    yaml_path = project / "rive.yaml"
    if not yaml_path.is_file():
        report.fail(f"{project} has no rive.yaml, so it is not a Rive CLI project.", "Create one with: rive create <folder>")
        return None
    yaml_text = yaml_path.read_text()
    out_dir = output_dir(project, yaml_text)
    files = list(project_files(project, out_dir))

    # 1. It compiles.
    code, verify, err = rive.json(str(project), "--verify", "--format=json")
    if not isinstance(verify, dict):
        report.fail(f"`rive --verify` did not run: {err or code}", "Run `rive doctor` and `rive update`, then check again.")
        return None
    problems = verify.get("data", {}).get("problems", []) or []
    errors = [p for p in problems if p.get("severity") == "error"]
    warnings = [p for p in problems if p.get("severity") == "warning"]
    if not verify.get("success") or errors:
        for problem in errors[:10] or [{"message": "; ".join(verify.get("errors", [])) or "build failed"}]:
            where = f'{problem.get("script", "")}:{problem.get("line", "")} ' if problem.get("script") else ""
            report.fail(f'Build error: {where}{problem.get("message", "")}')
        return None
    report.ok("The project compiles (`rive --verify`).")
    for problem in warnings[:5]:
        report.warn(f'Build warning at {problem.get("script")}:{problem.get("line")}: {problem.get("message", "")[:200]}')
    if len(warnings) > 5:
        report.warn(f"{len(warnings) - 5} more build warnings. See `rive {args.project} --verify`.")

    # 2. What is in it.
    code, inspect, err = rive.json("inspect", str(project), "--json")
    if not isinstance(inspect, dict):
        report.fail(f"`rive inspect` did not run: {err or code}")
        return None
    seen = {str(problem.get("message", "")) for problem in problems}
    for problem in inspect.get("problems", []) or []:
        if str(problem.get("message", "")) in seen:
            continue
        level = report.fail if problem.get("severity") == "error" else report.warn
        level(f'inspect reports {problem.get("code") or problem.get("kind")}: {str(problem.get("message", ""))[:200]}')
    scene = read_scene(inspect)
    if not scene["artboards"] and inspect.get("note"):
        # A project with scripts and no .rml: the build makes the artboard, so there is nothing to inspect.
        code, data, err = rive.json(str(project), "--quiet", "--data-dump=-", "--advance=2")
        made = isinstance(data, dict) and data.get("artboard") and data.get("stateMachine")
        if made:
            report.warn(
                f'This is a script-only project. The build makes artboard "{data["artboard"]}" with state machine "{data["stateMachine"]}", which this check cannot inspect.',
                "It can only be an Animation. For a Game, write the artboard, state machine and view model in a .rml file.",
            )
        else:
            report.fail(f"This script-only project did not run headless: {err or code}")
        check_playback_support(rive, report, project, yaml_text, files, inspect)
        return {"kind": "animation", "selection": None, "bindings": None}

    # 3. The scene Discera plays.
    chosen = default_selection(scene)
    selection = {
        "artboard": args.artboard or chosen["artboard"],
        "stateMachine": args.state_machine,
        "viewModel": args.view_model or chosen["viewModel"],
    }
    playable = [a for a in scene["artboards"] if a["stateMachines"]]
    if not playable:
        report.fail(
            "No artboard has a state machine. Discera needs a named artboard with a named state machine.",
            "Add a StateMachine to the artboard and set the artboard's defaultStateMachineId. See `rive docs state-machines`.",
        )
        return None
    artboard = next((a for a in scene["artboards"] if a["name"] == selection["artboard"]), None)
    if artboard is None:
        names = ", ".join(a["name"] or "?" for a in playable)
        report.fail(
            f"Discera cannot pick the artboard by itself: {len(playable)} artboards have a state machine ({names}).",
            "Tell this check which one with --artboard, and tell the host to choose it in the form. One playable artboard needs no choice.",
        )
        return None
    machines = artboard["stateMachines"]
    if not machines:
        report.fail(f'Artboard "{artboard["name"]}" has no state machine.', "Add a StateMachine to it. See `rive docs state-machines`.")
        return None
    if selection["stateMachine"] is None and len(machines) == 1:
        selection["stateMachine"] = machines[0]["name"]
    if selection["stateMachine"] is None:
        names = ", ".join(m["name"] or "?" for m in machines)
        report.fail(
            f'Artboard "{artboard["name"]}" has {len(machines)} state machines ({names}), so Discera cannot pick one by itself.',
            "Pass --state-machine, and tell the host to choose it in the form.",
        )
        return None
    if selection["stateMachine"] not in [m["name"] for m in machines]:
        report.fail(f'Artboard "{artboard["name"]}" has no state machine named "{selection["stateMachine"]}".')
        return None
    auto = chosen["artboard"] == selection["artboard"] and chosen["stateMachine"] == selection["stateMachine"]
    report.ok(
        f'Scene: artboard "{selection["artboard"]}", state machine "{selection["stateMachine"]}"'
        + (" (Discera's form selects both by itself)." if auto else " (the host must choose these in the form).")
    )
    for label, name in (("Artboard", selection["artboard"]), ("State machine", selection["stateMachine"])):
        if not is_valid_name(name):
            report.fail(f"{label} name {name!r} must contain a visible character and be at most 100 characters.")
    width, height = artboard.get("width") or 0, artboard.get("height") or 0
    if width and height and abs(width / height - 16 / 9) > 0.01:
        report.warn(
            f"The artboard is {width:g} x {height:g}. Discera shows uploaded files in a 16:9 frame, so this one is letterboxed.",
            "Use a 16:9 artboard such as 1280 x 720.",
        )

    # 4. Animation or game.
    model = next((m for m in scene["viewModels"] if m["name"] == selection["viewModel"]), None)
    inferred = "game" if model is not None and has_phase_enum(model) else "animation"
    kind = args.kind or inferred
    if args.kind and args.kind != inferred:
        if args.kind == "game":
            report.fail(
                "Discera will open this file as an Animation, not a Game.",
                "A game needs one view model with a default instance and an enum property holding ready, active, paused, locked and results.",
            )
        else:
            report.warn("Discera will open this file as a Game. The host can switch 'How it plays' to Animation.")
    else:
        report.ok(f"Discera will open this file as {'a Game' if kind == 'game' else 'an Animation'}.")

    result = {"kind": kind, "selection": selection, "bindings": None}
    if kind == "game":
        result["bindings"] = check_game(args, rive, report, project, scene, artboard, model, selection, chosen)

    check_playback_support(rive, report, project, yaml_text, files, inspect)
    if kind == "game" and result["bindings"] and result["bindings"].get("phase") and not report.starts_finished:
        check_accessibility(rive, report, project, artboard, result["bindings"]["phase"])

    riv = Path(args.riv).resolve() if args.riv else None
    if riv is None:
        name = read_yaml_value(yaml_text, "name")
        candidate = out_dir / f"{name}.riv" if name else None
        riv = candidate if candidate and candidate.is_file() else None
    if riv is not None:
        check_riv(report, riv, result)
    else:
        report.info(
            "No published .riv checked. After `rive <folder> --publish`, run this again with --riv <file>: "
            "publishing can add Rive's splash screen, which changes what the host must choose."
        )
    return result


def check_game(args, rive, report, project, scene, artboard, model, selection, chosen):
    if model is None:
        with_instances = [m["name"] for m in scene["viewModels"] if m["hasDefaultInstance"]]
        report.fail(
            "Discera cannot pick the view model by itself: "
            + (f"{len(with_instances)} view models have a default instance." if with_instances else "no view model has a default instance."),
            "Give the game one ViewModel with a ViewModelInstance, or pass --view-model and tell the host to choose it.",
        )
        return None
    if not model["hasDefaultInstance"]:
        report.fail(
            f'View model "{model["name"]}" has no default instance.',
            'Add <ViewModelInstance name="Default" exports="true"> inside the ViewModel and point defaultInstanceId at it.',
        )
    if artboard.get("viewModelId") != model["id"]:
        report.warn(
            f'Artboard "{artboard["name"]}" is not bound to view model "{model["name"]}", so the checks below may read another instance.',
            "Set viewModelId and viewModelInstanceId on the Artboard.",
        )
    default_machine = artboard.get("defaultStateMachineId")
    selected_machine = next((m for m in artboard["stateMachines"] if m["name"] == selection["stateMachine"]), None)
    if selected_machine and default_machine and selected_machine["id"] != default_machine:
        report.warn(
            f'"{selection["stateMachine"]}" is not the artboard\'s default state machine. The Rive CLI runs the default one, so the play checks did not test it.',
            "Point the artboard's defaultStateMachineId at the state machine Discera should play.",
        )

    bindings = default_bindings(model)
    automatic = dict(bindings)
    for pair in args.bind or []:
        role, _, name = pair.partition("=")
        if role not in ROLES or not name:
            report.fail(f"--bind {pair!r} is not role=property. Roles: {', '.join(ROLES)}.")
            continue
        bindings[role] = name
    properties = {prop["name"]: prop for prop in model["properties"]}
    good = True
    for role, definition in ROLES.items():
        name = bindings.get(role)
        if name is None:
            if definition["required"]:
                good = False
                taken = set(bindings.values())
                candidates = [
                    prop["name"]
                    for prop in model["properties"]
                    if prop["kind"] == definition["kind"] and prop["name"] not in taken
                ]
                if candidates:
                    report.fail(
                        f'Discera cannot tell which {definition["kind"]} property is "{role}": {", ".join(candidates)}.',
                        f'Name it "{role}" so the form connects it by itself, or pass --bind {role}=<property> and tell the host to map it in the form.',
                    )
                else:
                    report.fail(
                        f'No {definition["kind"]} property found for "{role}".',
                        f'Add a {definition["kind"]} property named "{role}" to view model "{model["name"]}".',
                    )
            else:
                report.info(f'Optional "{role}" is not bound. Bind it only if the game draws its own timer.')
            continue
        prop = properties.get(name)
        if prop is None:
            good = False
            report.fail(f'"{role}" is mapped to "{name}", which view model "{model["name"]}" does not have.')
            continue
        if prop["kind"] != definition["kind"]:
            good = False
            report.fail(f'"{name}" is a {prop["kind"]} property. "{role}" needs a {definition["kind"]} property.')
            continue
        if not is_valid_name(name):
            good = False
            report.fail(f'Property name {name!r} must contain a visible character and be at most 100 characters.')
        if role == "phase":
            missing = [value for value in PHASES if value not in (prop["enumValues"] or [])]
            if missing:
                good = False
                report.fail(
                    f'The enum behind "{name}" lacks: {", ".join(missing)}.',
                    "The enum's value keys must include ready, active, paused, locked and results, spelled exactly so.",
                )
    names = [name for name in bindings.values()]
    if len(set(names)) != len(names):
        good = False
        report.fail("Two roles point at the same property. Each role needs its own.")
    if not good:
        return bindings
    manual = [role for role in bindings if automatic.get(role) != bindings[role]]
    view_model_note = "" if chosen["viewModel"] == model["name"] else " The host must also choose the view model."
    report.ok(
        "Game data: "
        + ", ".join(f"{role} -> {name}" for role, name in bindings.items())
        + (
            f". The host must map {', '.join(manual)} by hand in the form."
            if manual
            else ". Discera's form connects all of them by itself."
        )
        + view_model_note
    )

    if not args.play:
        report.warn(
            "The game was not played, so the round rules are unchecked.",
            "Pass --play with the inputs that finish one game, for example: --play tap@Tap tap@Tap tap@Done",
        )
        return bindings
    try:
        steps = parse_steps(args.play)
    except ValueError as error:
        report.fail(str(error))
        return bindings
    reserved = {bindings["score"], bindings["completed"]}
    if any(step[0] == "data" and step[2] in reserved for step in steps):
        report.fail("--play may not set the score or the finished flag. Only the game writes those.")
        return bindings
    play_game(args, rive, report, project, artboard["name"], bindings, steps)
    return bindings


def play_game(args, rive, report, project, artboard, bindings, steps):
    score, completed, phase = bindings["score"], bindings["completed"], bindings["phase"]
    max_points = args.max_points

    def run(phase_value, flags):
        return dump(rive, project, artboard, [f"--data={phase}={phase_value}", "--advance=2", *flags])

    # A fresh game is unfinished.
    values, err = run("ready", [])
    if values is None:
        report.fail(f"Could not run the scene headless: {err}")
        return
    if values.get(completed) is not False:
        report.fail(
            f'"{completed}" is already true before anyone plays. Discera ignores a game that starts finished.',
            f'Give "{completed}" the default value false and set it only when the game ends.',
        )
        report.starts_finished = True
        return
    report.ok("A fresh game starts unfinished.")

    centers, err = semantic_centers(rive, project, artboard, [f"--data={phase}=active", "--advance=2"])
    if centers is None:
        centers = {}
        report.warn(f"Could not read the accessibility tree: {err}")

    # Outside `active`, input changes nothing.
    start_score = values.get(score)
    leaks = []
    for locked_phase in ("ready", "paused", "locked", "results"):
        values, err = run(locked_phase, step_flags(steps, centers))
        if values is None:
            report.fail(f"The scene failed while phase was {locked_phase}: {err}")
            return
        if values.get(completed) is not False or values.get(score) != start_score:
            leaks.append(
                f"{locked_phase} (score {values.get(score)}, finished {str(values.get(completed)).lower()})"
            )
    if leaks:
        report.fail(
            "The game takes input outside the active phase: " + "; ".join(leaks) + ".",
            "Gate every listener on phase == active and finished == false. The starter game moves its hit areas off the artboard while it waits.",
        )
    else:
        report.ok("While phase is ready, paused, locked or results, the same inputs change nothing.")

    # During `active`, the play sequence finishes the game with a valid score.
    values, err = run("active", step_flags(steps))
    if values is None:
        report.fail(
            f"The play sequence failed while phase was active: {err}",
            f"Check each label and coordinate. `rive <folder> --semantics=- --data={phase}=active --advance=2` lists the labelled controls.",
        )
        return
    final_score = values.get(score)
    if values.get(completed) is not True:
        report.fail(
            f'After the play sequence, "{completed}" is still false (score {final_score}). A game that never finishes sends no score.',
            f'Make sure the sequence really ends the game, and that the game sets "{completed}" to true while phase is active.',
        )
        return
    whole = isinstance(final_score, (int, float)) and not isinstance(final_score, bool) and float(final_score).is_integer()
    if not whole or final_score < 0:
        report.fail(
            f"The game finished with score {final_score}. Discera accepts only a whole number from 0 to {max_points}.",
            "Round the score inside the file and keep it at 0 or above. Discera rejects other values; it does not round them.",
        )
    elif final_score > max_points:
        report.fail(
            f"The game finished with score {int(final_score)}, above the highest valid score of {max_points}.",
            f"If the game is meant to reach {int(final_score)}, pass --max-points {int(final_score)} and tell the host to set that as Highest valid score. Otherwise cap the score inside the file. Discera rejects a higher score; it does not cap it.",
        )
    else:
        report.ok(f"Played while active, the game finishes with score {int(final_score)} (valid for a highest score of {max_points}).")

    check_pause(rive, report, run, steps, centers, score, completed, phase, max_points)
    check_time_running_out(rive, report, run, steps, bindings, score, completed)

    # Finished stays finished, and the score stops moving.
    after, err = run("active", [*step_flags(steps), *step_flags(steps, centers), f"--data={phase}=locked", "--advance=30"])
    if after is None:
        report.warn(f"Could not check the finished state: {err}")
    elif after.get(completed) is not True:
        report.fail(
            f'"{completed}" went back to false after the game ended.',
            "Use a durable boolean, not a trigger or a pulse. Leave it true for the rest of the round.",
        )
    elif after.get(score) != final_score:
        report.fail(
            f"The score changed from {final_score} to {after.get(score)} after the game ended.",
            "Stop taking input once the game is finished.",
        )
    else:
        report.ok("After finishing, the game stays finished and its score no longer changes.")


def split_steps(steps):
    """The play sequence cut after half of its inputs: (first part, the rest)."""
    inputs = [index for index, step in enumerate(steps) if step[0] in ("semantic", "pointer")]
    if len(inputs) < 2:
        return [], steps
    cut = inputs[len(inputs) // 2]
    return steps[:cut], steps[cut:]


def check_pause(rive, report, run, steps, centers, score, completed, phase, max_points):
    """A pause in the middle keeps the score, takes no input, and lets the game go on afterwards."""
    first, rest = split_steps(steps)
    before, err = run("active", step_flags(first))
    if before is None:
        report.warn(f"Could not check pausing: {err}")
        return
    if before.get(completed) is True:
        return
    pause = [f"--data={phase}=paused", "--advance=30", *step_flags(rest, centers), "--advance=30"]
    paused, err = run("active", [*step_flags(first), *pause])
    if paused is None:
        report.warn(f"Could not check pausing: {err}")
        return
    if paused.get(score) != before.get(score) or paused.get(completed) is not False:
        report.fail(
            f"Pausing changed the game: score {before.get(score)} became {paused.get(score)}, finished {str(paused.get(completed)).lower()}.",
            "While phase is paused the game must freeze: no input, no clock, no finish.",
        )
        return
    resumed, err = run("active", [*step_flags(first), *pause, f"--data={phase}=active", "--advance=2", *step_flags(rest)])
    if resumed is None:
        report.fail(f"After a pause the play sequence no longer works: {err}", "Return to the playing state when phase is active again.")
        return
    end = resumed.get(score)
    kept = isinstance(end, (int, float)) and isinstance(before.get(score), (int, float)) and end >= before.get(score)
    if resumed.get(completed) is not True or not kept:
        report.fail(
            f"After a pause in the middle, the game ends with score {end}, finished {str(resumed.get(completed)).lower()}.",
            "A pause must keep the score and progress, and the game must take input again when phase returns to active.",
        )
    else:
        report.ok("A pause in the middle keeps the score, takes no input, and the game finishes after it.")


def check_time_running_out(rive, report, run, steps, bindings, score, completed):
    """A player who is still playing when the clock runs down should keep what they earned."""
    first, _ = split_steps(steps)
    remaining = bindings.get("remainingSeconds")
    countdown = []
    for seconds in (5, 4, 3, 2, 1):
        if remaining:
            countdown.append(f"--data={remaining}={seconds}")
        countdown.append("--advance=1s")
    values, err = run("active", [*step_flags(first), *countdown])
    if values is None:
        report.warn(f"Could not check the end of the round: {err}")
        return
    if values.get(completed) is True:
        report.ok(f"A player still playing when time runs down keeps their score ({values.get(score)}).")
    else:
        report.warn(
            "A player who has not finished when time runs out sends no score: the game did not end by itself in the last 5 seconds.",
            "Add a last call (finish when remainingSeconds falls to 3 while phase is active), unless losing the score is intended.",
        )


def check_playback_support(rive, report, project, yaml_text, files, inspect):
    # Scripts.
    if read_yaml_value(yaml_text, "scripting") == "wasm" or any(path.suffix == ".as" for path in files):
        report.fail(
            "The project uses WebAssembly scripting (scripting: wasm, or .as files). Discera refuses WebAssembly scripts.",
            "Write scripts in Luau (.luau) with the default scripting: bytecode, or use state machines and data binding only.",
        )
    if any(path.suffix == ".luau" for path in files):
        report.info(
            "The project has Luau scripts. Publish with `rive <folder> --publish`: the web runtime refuses unsigned scripts."
        )

    # Object types.
    _, summary, err = rive.json("inspect", str(project), "--summary")
    if not isinstance(summary, dict):
        report.warn(f"Could not list object types: {err}")
        return
    counts = {}
    total = summary.get("roots", {}).get("objects", 0)
    for name, count in (summary.get("roots", {}).get("types", {}) or {}).items():
        counts[name] = counts.get(name, 0) + count
    for artboard in summary.get("artboards", []):
        total += artboard.get("objects", 0)
        for name, count in (artboard.get("types", {}) or {}).items():
            counts[name] = counts.get(name, 0) + count
    keys = type_keys(rive, sorted(counts))
    supported = set(LIMITS["objectTypeKeys"])
    editor_only = set(LIMITS["editorOnlyObjectTypeKeys"])
    refused = LIMITS["refusedObjectTypeKeys"]
    newer = LIMITS["newerRuntimeObjectTypeKeys"]
    fixes = {
        "unbounded_string_templates": "Remove the string template converter. Build text another way, or show numbers as shapes.",
        "webassembly_scripts": "Use Luau scripts, or state machines and data binding only.",
        "unsupported_embedded_asset": "Embed only PNG, JPEG or WebP images, fonts, audio, Luau scripts and shaders. Remove other data files.",
    }
    unknown = sorted(name for name in counts if name not in keys)
    bad = False
    for name in sorted(counts):
        key = keys.get(name)
        if key is None or key in editor_only:
            # Editor-side helpers are left out of a published .riv.
            continue
        if str(key) in refused:
            bad = True
            report.fail(
                f"The file contains {counts[name]} x {name} (object type {key}), which Discera refuses.",
                fixes.get(refused[str(key)]["reason"]),
            )
        elif str(key) in newer:
            bad = True
            report.fail(
                f"The file contains {counts[name]} x {name} (object type {key}), which is newer than the Rive runtime Discera plays ({LIMITS['riveWebRuntime']}).",
                f"Remove it, or build the effect from older features. `rive schema {name}` describes it.",
            )
        elif key not in supported:
            bad = True
            report.warn(
                f"This check does not know {name} (object type {key}); your Rive CLI is newer than the check. Discera's upload decides.",
                f"If the upload refuses object type {key}, remove every {name}.",
            )
    if unknown:
        report.warn(f"Could not look up these types with `rive schema`: {', '.join(unknown)}.")
    if counts and not bad:
        report.ok(f"Everything in the build is playable by Discera's Rive runtime ({LIMITS['riveWebRuntime']}).")
    if total > LIMITS["maxObjects"]:
        report.fail(f"The file has {total:,} objects. Discera accepts at most 200,000, counting nested artboards.", "Simplify the artboards.")

    # Images.
    referenced = {
        str(node.get("file"))
        for root in inspect.get("roots", [])
        for node in walk(root)
        if node.get("type") == "ImageAsset" and node.get("file")
    }
    pixels = 0
    for path in files:
        if path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        relative = path.relative_to(project).as_posix()
        if referenced and relative not in referenced:
            continue
        size = image_size(path)
        if size is None:
            report.fail(f"{relative} is not a readable PNG, JPEG or WebP image.", "Export it again in one of those formats.")
            continue
        pixels += size[0] * size[1]
        if max(size) > LIMITS["maxImageEdgePx"]:
            report.fail(f"{relative} is {size[0]} x {size[1]} px. Each edge may be at most 4,096 px.", "Scale the image down.")
    if pixels > LIMITS["maxImagePixels"]:
        report.fail(
            f"The images total {pixels:,} pixels. Discera accepts at most 16,777,216 across all embedded images.",
            "Scale images down or use fewer of them.",
        )


def check_accessibility(rive, report, project, artboard, phase):
    centers, _ = semantic_centers(rive, project, artboard["name"], [f"--data={phase}=active", "--advance=2"])
    if centers is None:
        return
    if centers:
        report.ok(f"Keyboard and screen-reader players get these controls: {', '.join(sorted(centers))}.")
    else:
        report.warn(
            "The game has no labelled controls, so it plays with touch or a pointer only.",
            'Put <SemanticData role="button" label="..."/> on each control and add a semantic trigger to its listener. See `rive docs semantics`.',
        )


def main():
    parser = argparse.ArgumentParser(
        description="Check a Rive CLI project against what Discera needs before you publish and upload it.",
        epilog="--play steps: tap@Label, increase@Label, decrease@Label, click@x,y, drag@x1,y1>x2,y2, wait:30 (frames), wait:1s, set:name=value.",
    )
    parser.add_argument("project", nargs="?", help="the project folder (the one with rive.yaml)")
    parser.add_argument("--kind", choices=("game", "animation"), help="what the file should be; default: detect")
    parser.add_argument("--artboard", help="artboard to play, when the file has several playable ones")
    parser.add_argument("--state-machine", help="state machine to play, when the artboard has several")
    parser.add_argument("--view-model", help="view model to bind, when several have a default instance")
    parser.add_argument("--bind", action="append", metavar="ROLE=PROPERTY", help="map a role to a non-standard property name; repeatable")
    parser.add_argument("--max-points", type=int, default=LIMITS["defaultMaxPoints"], help="the item's highest valid score in Discera (default 1000)")
    parser.add_argument("--play", nargs="+", metavar="STEP", help="the inputs that finish one game, in order")
    parser.add_argument("--riv", help="a published .riv to check for size and format")
    parser.add_argument("--rive", default=os.environ.get("RIVE_CLI", "rive"), help="the Rive CLI binary (default: $RIVE_CLI or rive)")
    parser.add_argument("--explain-type", type=int, metavar="KEY", help="name the Rive object type a Discera upload refusal reported")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args()

    rive = Rive(args.rive)
    code, out, err = rive.run("--version")
    if code != 0:
        print(f"FAIL  The Rive CLI is not available ({(err or out).strip()}).")
        print("      -> Install it: https://rive.app/docs/cli/getting-started  (or set RIVE_CLI to the binary)")
        return 1
    match = re.search(r"(\d+\.\d+\.\d+)", out)
    rive.version = match.group(1) if match else None

    if args.explain_type is not None:
        return explain_type(rive, args.explain_type)
    if not args.project:
        parser.error("give the project folder")
    if not 1 <= args.max_points <= LIMITS["maxPointsCeiling"]:
        parser.error("--max-points must be from 1 to 10000")

    report = Report()
    result = check_project(args, rive, report)
    if args.json:
        print(json.dumps({"passed": not report.failed, "result": result, "checks": report.lines}, indent=2))
    else:
        print(f"Discera check for {args.project} (Rive CLI {rive.version or 'unknown'})\n")
        report.print()
        print()
        print("Ready for Discera." if not report.failed else "Not ready: fix the FAIL lines and run this again.")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())

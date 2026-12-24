#!/usr/bin/env python3
"""Страж состава коммита: во время стройки в коммит попадает только названное.

Ставится на событие PreToolUse и делает две вещи, пока в проекте идёт стройка:
запрещает сплошной захват дерева (`git add -A`, `git add .`, `git commit -a`) и
требует явную область коммита (`git commit -m message -- <пути>`).

Зачем механизм. Правило «коммить перечислением путей» записано и в скилле
стройки, и в брифе блок-агента — подробно, с примерами и купленными уроками. Оно
было нарушено дважды за три дня: посторонний документ уехал в коммит про защиту
от подделки запросов, а каталог Dodo IS на 8228 строк — в коммит «волна принята,
задачи закрыты». Автор коммита каждый раз не знал, что он несёт. Правило,
адресованное вниманию, проигрывает моменту, когда «надо просто закоммитить», —
поэтому здесь оно превращено в отказ.

Границы, без которых страж вреден:

1. **Вне стройки он не существует.** Нет маркера стройки в этом дереве — выход
   без единого решения. Сплошной `add` в своей работе владельца никого не
   касается, и запрещать его — значит сделать стража тем, что снимают целиком.
2. **Он не угадывает «чужое».** Отличить чужой файл от своего надёжно нельзя, а
   ложный запрет останавливает стройку на ровном месте. Поэтому запрет только на
   форму команды: коммит должен явно называть пути и не включать весь индекс.
3. **Он не ломает сессию собой.** Любая ошибка, любой мусор на входе — выход 0 и
   молчание.
"""

import importlib.util
import json
import os
import re
import shlex
import sys
from pathlib import Path

# Разделители команд в одной строке: сплошной add прячется в середине цепочки
# (`cd x && git add -A && git commit -m ...`) не реже, чем стоит отдельно.
SEPARATORS = ("&&", "||", ";", "|", "\n")

# Аргументы `git add`, означающие «всё, что найдёшь», а не конкретный путь.
ADD_SWEEPING = {"-A", "--all", "--no-ignore-removal", "-u", "--update", ".", ":/", "*"}

# Начало heredoc: `<<DELIM`, `<<-DELIM`, `<<'DELIM'`, `<<"DELIM"`.
HEREDOC_START = re.compile(r"<<(-)?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")


def strip_heredocs(command: str) -> str:
    """Убирает тело heredoc — это данные, записываемые в файл, а не команды.

    Страж ищет запрещённую форму по подстроке в тексте и не различает
    исполняемую часть от данных (issue #94): `git add -A`, встретившийся
    внутри записываемого heredoc'ом файла (тест, шаблон, тело issue), не
    исполняется и не должен читаться как чужая команда. Разбор наивный —
    строка-терминатор ищется по точному совпадению, как это делает сам
    shell, — и рассчитан закрыть частый случай (агент пишет файл через
    heredoc), а не разобрать shell целиком.
    """
    lines = command.split("\n")
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        match = HEREDOC_START.search(line)
        if not match:
            i += 1
            continue
        strip_tabs = match.group(1) == "-"
        delimiter = match.group(3)
        i += 1
        while i < len(lines):
            candidate = lines[i].lstrip("\t") if strip_tabs else lines[i]
            i += 1
            if candidate == delimiter:
                break
    return "\n".join(out)


def load_keep_building():
    """Общий источник правды о том, идёт ли стройка.

    Модуль лежит рядом, но его имя с дефисом обычным import не берётся. Своя
    копия логики маркера была бы третьим местом, где она живёт, и разошлась бы
    с остальными молча.
    """
    path = Path(__file__).resolve().parent / "keep-building.py"
    spec = importlib.util.spec_from_file_location("furca_keep_building", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_is_running(cwd: str) -> bool:
    try:
        kb = load_keep_building()
        root = kb.project_root(cwd)
        return bool(kb.read_marker(kb.marker_path(root)))
    except Exception:
        return False


def segments(command: str):
    parts = [command]
    for sep in SEPARATORS:
        parts = [chunk for part in parts for chunk in part.split(sep)]
    return [p.strip() for p in parts if p.strip()]


def sweeping_reason(segment: str):
    """Название нарушения, если сегмент сгребает дерево целиком, иначе None."""
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    if len(words) < 2 or os.path.basename(words[0]) != "git":
        return None

    # Глобальные ключи (`git -C dir add …`) стоят до подкоманды.
    idx = 1
    while idx < len(words) and words[idx].startswith("-"):
        idx += 2 if words[idx] in ("-C", "-c", "--git-dir", "--work-tree") else 1
    if idx >= len(words):
        return None
    sub, args = words[idx], words[idx + 1:]

    if sub == "add":
        hit = [a for a in args if a in ADD_SWEEPING]
        if hit:
            return f"git add {' '.join(hit)}"
    if sub == "commit":
        for a in args:
            if a == "--all":
                return "git commit --all"
            # Короткая связка: -a, -am, -avm. `--amend` сюда не попадает — это
            # длинный ключ и правка последнего коммита, а не захват дерева.
            if a.startswith("-") and not a.startswith("--") and "a" in a[1:]:
                return f"git commit {a}"
    return None


def commit_scope_reason(segment: str):
    """Accept only a bounded Git commit form with literal path arguments.

    Git commits with paths use --only semantics, leaving unrelated staged entries
    alone. An add earlier in the shell command cannot establish commit ownership.
    Unknown options and amend require a separate scope proof and are refused here.
    """
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    if len(words) < 2 or os.path.basename(words[0]) != "git":
        return None
    idx = 1
    while idx < len(words) and words[idx].startswith("-"):
        idx += 2 if words[idx] in ("-C", "-c", "--git-dir", "--work-tree") else 1
    if idx >= len(words) or words[idx] != "commit":
        return None
    args = words[idx + 1:]
    reason = ("During a guarded build, use git commit --only -m <message> -- <paths>. "
              "An unscoped commit can include another session’s staged work, even after "
              "git add <paths> in the same command. Unsupported options, amend and "
              "dynamic/pathspec scopes require an exact scope proof; leave other staged work unchanged.")
    i = 0
    while i < len(args) and args[i] != "--":
        option = args[i]
        if option in ("-m", "--message"):
            i += 2
            if i > len(args):
                return reason
            continue
        if option.startswith("--message=") or option in ("--only", "--quiet", "--verbose", "--signoff"):
            i += 1
            continue
        if option.startswith("-") and not option.startswith("--"):
            flags = option[1:]
            consumed = False
            for pos, flag in enumerate(flags):
                if flag == "m":
                    i += 1 if pos + 1 < len(flags) else 2
                    consumed = True
                    break
                if flag not in "qvso":
                    return reason
            if consumed:
                if i > len(args):
                    return reason
                continue
            if flags:
                i += 1
                continue
        return reason
    paths = args[i + 1:]
    if not paths or any(p in (".", "..") or not p or p.startswith(("-", ":", "~"))
                        or any(c in p for c in "*?[]{}$`\n") for p in paths):
        return reason
    return None


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        return 0
    if not isinstance(payload, dict) or payload.get("tool_name") != "Bash":
        return 0

    command = str((payload.get("tool_input") or {}).get("command") or "")
    if not command or "git" not in command:
        return 0

    cwd = payload.get("cwd") or os.getcwd()
    if not build_is_running(cwd):
        return 0

    command = strip_heredocs(command)

    for segment in segments(command):
        reason = sweeping_reason(segment)
        if reason:
            deny(
                f"«{reason}» во время стройки не используется. В рабочем дереве "
                "лежит не только твоя работа: параллельная сессия владельца, "
                "данные, положенные рядом для сверки, недописанные файлы "
                "соседнего агента. Сплошной захват уносит их в твой коммит под "
                "твоим сообщением, и автор коммита не знает, что он несёт "
                "(случалось дважды: посторонний документ и каталог на 8228 "
                "строк).\n"
                "Перечисли пути: git add <файл> <файл>. Не знаешь состав — "
                "посмотри git status --short и назови нужное поимённо."
            )
            return 0

    for segment in segments(command):
        reason = commit_scope_reason(segment)
        if reason:
            deny(reason)
            return 0
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        # Сломанный страж обязан быть незаметным, а не заклинившим: он запрещает
        # вызовы, и его отказ не должен превращаться в отказ работать.
        sys.exit(0)

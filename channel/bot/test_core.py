"""Тесты чистой логики канала.

Гоняются без Docker и без сети: `bash test/channel.test.sh` из корня репозитория.
Проверяется в первую очередь то, что решает вопросы доступа, — потому что ошибка
здесь означает «в канал пустили чужого», а не «неаккуратно выглядит».
"""

from __future__ import annotations

import base64
import ast
import asyncio
import importlib.util
from datetime import datetime
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

import core

from core import (
    KINDS,
    TELEGRAM_TEXT_LIMIT,
    chunk_text,
    inbound_reply_text,
    is_owner,
    outbound_text,
    parse_ack,
    parse_bearer,
    secret_ok,
    valid_project,
    validate_notify,
    visible_to,
)


class TestParseBearer(unittest.TestCase):
    def test_takes_token_from_valid_header(self):
        self.assertEqual(parse_bearer("Bearer abc123"), "abc123")

    def test_scheme_is_case_insensitive(self):
        # RFC 7235: схема регистронезависима, и клиенты этим пользуются.
        self.assertEqual(parse_bearer("bearer abc123"), "abc123")
        self.assertEqual(parse_bearer("BEARER abc123"), "abc123")

    def test_tolerates_extra_spaces_around_token(self):
        self.assertEqual(parse_bearer("Bearer   abc123  "), "abc123")

    def test_rejects_everything_that_is_not_bearer(self):
        for header in (None, "", "abc123", "Basic abc123", "Bearer", "Bearer   "):
            with self.subTest(header=header):
                self.assertIsNone(parse_bearer(header))


class TestSecretOk(unittest.TestCase):
    def test_matching_secret_passes(self):
        self.assertTrue(secret_ok("s3cret", "s3cret"))

    def test_different_secret_fails(self):
        self.assertFalse(secret_ok("s3cret", "other"))

    def test_empty_expected_is_a_lock_not_a_pass(self):
        # Незаполненная переменная окружения не должна открывать дверь всем.
        for expected in (None, ""):
            with self.subTest(expected=expected):
                self.assertFalse(secret_ok("anything", expected))

    def test_missing_supplied_fails(self):
        for supplied in (None, ""):
            with self.subTest(supplied=supplied):
                self.assertFalse(secret_ok(supplied, "s3cret"))


class TestIsOwner(unittest.TestCase):
    def test_number_and_string_are_the_same_owner(self):
        # Telegram отдаёт число, в окружении лежит строка: 123 == "123" ложно.
        self.assertTrue(is_owner(744230399, "744230399"))
        self.assertTrue(is_owner("744230399", 744230399))

    def test_stranger_is_rejected(self):
        self.assertFalse(is_owner(999, "744230399"))

    def test_unset_owner_rejects_everyone(self):
        for owner in (None, "", "   "):
            with self.subTest(owner=owner):
                self.assertFalse(is_owner(744230399, owner))

    def test_substring_is_not_a_match(self):
        # «7442» не должен пройти как префикс владельца.
        self.assertFalse(is_owner(7442, "744230399"))


class TestValidateNotify(unittest.TestCase):
    def valid(self, **over):
        payload = {"kind": "block", "project": "forge", "text": "часть готова"}
        payload.update(over)
        return payload

    def test_accepts_valid_payload(self):
        ok, err = validate_notify(self.valid())
        self.assertTrue(ok)
        self.assertIsNone(err)

    def test_accepts_every_declared_kind(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                ok, _ = validate_notify(self.valid(kind=kind))
                self.assertTrue(ok)

    def test_rejects_unknown_kind(self):
        ok, err = validate_notify(self.valid(kind="whatever"))
        self.assertFalse(ok)
        self.assertIn("kind", err)

    def test_rejects_empty_or_blank_text(self):
        for text in ("", "   ", None, 42):
            with self.subTest(text=text):
                ok, err = validate_notify(self.valid(text=text))
                self.assertFalse(ok)
                self.assertIn("text", err)

    def test_rejects_bad_project(self):
        for project in ("", " leading", "с кириллицей", "x" * 65, None, "sla/sh"):
            with self.subTest(project=project):
                ok, err = validate_notify(self.valid(project=project))
                self.assertFalse(ok)
                self.assertIn("project", err)

    def test_rejects_non_object_body(self):
        for payload in (None, [], "строка", 7):
            with self.subTest(payload=payload):
                ok, err = validate_notify(payload)
                self.assertFalse(ok)
                self.assertIn("JSON", err)


class TestChunkText(unittest.TestCase):
    def test_short_text_stays_one_piece(self):
        self.assertEqual(chunk_text("коротко"), ["коротко"])

    def test_splits_on_line_breaks(self):
        text = "\n".join(["строка"] * 100)
        parts = chunk_text(text, limit=50)
        self.assertGreater(len(parts), 1)
        for part in parts:
            self.assertLessEqual(len(part), 50)
        # Ни одна строка не разорвана посередине.
        for part in parts:
            for line in part.split("\n"):
                self.assertEqual(line, "строка")

    def test_line_longer_than_limit_is_cut_hard(self):
        # Иначе такую строку нельзя отправить вообще.
        parts = chunk_text("x" * 25, limit=10)
        self.assertEqual(parts, ["x" * 10, "x" * 10, "x" * 5])

    def test_nothing_is_lost_or_duplicated(self):
        text = "\n".join("строка {}".format(i) for i in range(200))
        parts = chunk_text(text, limit=64)
        self.assertEqual("\n".join(parts).replace("\n", ""), text.replace("\n", ""))

    def test_default_limit_is_the_telegram_one(self):
        parts = chunk_text("y" * (TELEGRAM_TEXT_LIMIT + 10))
        self.assertEqual(len(parts), 2)
        self.assertEqual(len(parts[0]), TELEGRAM_TEXT_LIMIT)

    def test_zero_limit_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            chunk_text("что-нибудь", limit=0)


class TestOutboundText(unittest.TestCase):
    def test_header_carries_mark_and_project(self):
        out = outbound_text("question", "forge", "какой порт брать?")
        self.assertTrue(out.startswith("❓"))
        self.assertIn("forge", out)
        self.assertIn("какой порт брать?", out)

    def test_every_kind_has_its_own_mark(self):
        marks = {outbound_text(k, "p", "t").split(" ")[0] for k in KINDS}
        self.assertEqual(len(marks), len(KINDS), "значки типов не должны совпадать")

    def test_text_is_passed_through_not_rewritten(self):
        # Формулировки присылает система; канал их не переписывает.
        body = "Часть api готова.\nПроверено: curl вернул 200."
        self.assertIn(body, outbound_text("block", "forge", body))

    def test_kinds_that_await_an_answer_ask_for_a_reply(self):
        # Реплай — единственный способ узнать, какому проекту адресован ответ:
        # текст ответа сам по себе про проект ничего не говорит.
        for kind in ("question", "alert"):
            with self.subTest(kind=kind):
                self.assertIn("реплаем", outbound_text(kind, "shop", "текст").lower())

    def test_kinds_that_await_nothing_carry_no_hint(self):
        for kind in ("block", "done"):
            with self.subTest(kind=kind):
                self.assertNotIn("реплаем", outbound_text(kind, "shop", "текст").lower())


class TestVisibleTo(unittest.TestCase):
    """Правило адресации ответов — то самое, ради которого всё и затевалось.

    Ровно здесь решается, съест ли одна стройка ответ, адресованный другой.
    Поэтому правило живёт одной функцией, а не переписывается в каждом запросе.
    """

    def test_answer_of_one_project_is_hidden_from_another(self):
        self.assertFalse(visible_to("shop", "blog"))

    def test_answer_of_a_project_is_visible_to_that_project(self):
        self.assertTrue(visible_to("shop", "shop"))

    def test_answer_without_an_address_is_visible_to_everyone(self):
        # Ответ не реплаем адресата не имеет. Спрятать его — значит потерять
        # совсем: деградация до сегодняшнего поведения лучше молчаливой потери.
        self.assertTrue(visible_to(None, "shop"))

    def test_caller_that_did_not_name_itself_sees_everything(self):
        # Обратная совместимость: клиент без параметра работает как раньше.
        self.assertTrue(visible_to("shop", None))
        self.assertTrue(visible_to(None, None))


class TestValidProject(unittest.TestCase):
    def test_accepts_ordinary_name(self):
        for name in ("shop", "forge", "my-app_2", "Some Project 1.0"):
            with self.subTest(name=name):
                self.assertTrue(valid_project(name))

    def test_rejects_junk(self):
        for name in (None, "", " ", 42, "-starts-with-dash", "кириллица", "x" * 65):
            with self.subTest(name=name):
                self.assertFalse(valid_project(name))


class TestParseAck(unittest.TestCase):
    def test_takes_ids_and_project(self):
        data, error = parse_ack({"ids": [1, 2], "project": "shop"})
        self.assertIsNone(error)
        self.assertEqual(data, {"ids": [1, 2], "project": "shop",
                                "claim_unaddressed": {"ids": []}})

    def test_project_is_optional(self):
        # Legacy omission is parsed but grants no mutation rights.
        data, error = parse_ack({"ids": [3]})
        self.assertIsNone(error)
        self.assertEqual(data["ids"], [3])
        self.assertIsNone(data["project"])

    def test_numeric_strings_are_accepted_as_ids(self):
        data, error = parse_ack({"ids": ["7"]})
        self.assertIsNone(error)
        self.assertEqual(data["ids"], [7])

    def test_rejects_body_without_ids(self):
        for payload in (None, {}, {"project": "shop"}, {"ids": "1,2"}, []):
            with self.subTest(payload=payload):
                data, error = parse_ack(payload)
                self.assertIsNone(data)
                self.assertTrue(error)

    def test_rejects_ids_that_are_not_numbers(self):
        data, error = parse_ack({"ids": ["abc"]})
        self.assertIsNone(data)
        self.assertTrue(error)

    def test_rejects_malformed_project(self):
        # Негодное имя проекта — отказ, а не молчаливое «считаю, что не назвался»:
        # иначе опечатка в имени тихо превращается в «вижу и помечаю всё».
        data, error = parse_ack({"ids": [1], "project": "кириллица"})
        self.assertIsNone(data)
        self.assertTrue(error)


class TestAckClaim(unittest.TestCase):
    def test_explicit_subset(self):
        data, error = parse_ack({"ids": [1, 2], "project": "shop",
                                 "claim_unaddressed": {"ids": [2]}})
        self.assertIsNone(error)
        self.assertEqual(data["claim_unaddressed"]["ids"], [2])

    def test_invalid_claims(self):
        for claim in (None, True, [], {}, {"ids": []}, {"ids": "*"},
                      {"ids": [3]}, {"ids": [True]}, {"ids": ["2"]},
                      {"ids": [2], "project": "other"}):
            with self.subTest(claim=claim):
                data, error = parse_ack({"ids": [1, 2], "project": "shop",
                                         "claim_unaddressed": claim})
                self.assertIsNone(data)
                self.assertEqual(error, "invalid_ack_claim")
        for project in (None, "", " ", [], "*"):
            data, error = parse_ack({"ids": [1], "project": project,
                                     "claim_unaddressed": {"ids": [1]}})
            self.assertIsNone(data)
            self.assertTrue(error)

    def test_visibility_is_not_mutation_permission(self):
        for project in ("shop", "blog", None):
            self.assertTrue(visible_to(None, project))
            self.assertFalse(core.may_ack(1, None, project))
        self.assertTrue(core.may_ack(1, None, "shop", [1]))
        self.assertFalse(core.may_ack(1, None, None, [1]))
        self.assertFalse(core.may_ack(1, "blog", "shop", [1]))
        self.assertTrue(core.may_ack(1, "shop", "shop"))
        self.assertFalse(core.may_ack(1, "shop", None))


def load_fake_db():
    # No config, provider, database driver, or real main import.
    spec = importlib.util.spec_from_file_location(
        "ack_test_db", Path(__file__).with_name("db.py"))
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"asyncpg": types.ModuleType("asyncpg")}):
        spec.loader.exec_module(module)
    return module


class AckConnection:
    """In-memory row/transaction model, not proof of PostgreSQL execution."""

    def __init__(self):
        self.rows = {1: {"project": "shop", "acked": False},
                     2: {"project": "blog", "acked": False},
                     3: {"project": None, "acked": False}}
        self.lock = asyncio.Lock()
        self.queries = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    def acquire(self):
        return self

    def transaction(self):
        return self.lock

    async def fetch(self, sql, ids):
        assert self.lock.locked()
        assert "order by id for update" in sql
        self.queries.append(sql)
        return [{"id": i, "project": self.rows[i]["project"]}
                for i in sorted(set(ids)) if i in self.rows]

    async def execute(self, sql, ids, project, claims):
        assert self.lock.locked()
        # Assert the actual statement boundary, independent of the row model.
        for clause in ("set project = $2, acked_at = now()",
                       "id = any($1::bigint[])", "acked_at is null",
                       "$2::text is not null",
                       "project = $2 or (project is null and id = any($3::bigint[]))"):
            assert clause in sql, clause
        self.queries.append(sql)
        touched = 0
        for i in set(ids):
            row = self.rows.get(i)
            if (row and not row["acked"] and project is not None
                    and (row["project"] == project
                         or (row["project"] is None and i in claims))):
                row.update(project=project, acked=True)
                touched += 1
        return "UPDATE {}".format(touched)


class TestAckConnection(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = load_fake_db()
        self.conn = AckConnection()

    async def test_mixed_batch_without_claim_leaves_null_pending(self):
        result = await self.db.ack_inbound(self.conn, [1, 2, 3], "shop")
        self.assertEqual(result, (1, [2, 3]))
        self.assertFalse(self.conn.rows[3]["acked"])
        self.assertIsNone(self.conn.rows[3]["project"])

    async def test_claim_retry_and_foreign_claim(self):
        self.assertEqual(await self.db.ack_inbound(
            self.conn, [1, 2, 3], "shop", [2, 3]), (2, [2]))
        self.assertEqual(self.conn.rows[3]["project"], "shop")
        self.assertEqual(await self.db.ack_inbound(
            self.conn, [1, 3], "shop", [3]), (0, []))
        self.assertEqual(await self.db.ack_inbound(
            self.conn, [3], "blog", [3]), (0, [3]))

    async def test_legacy_omission_grants_no_rights(self):
        self.assertEqual(await self.db.ack_inbound(
            self.conn, [1, 2, 3]), (0, [1, 2, 3]))
        self.assertFalse(any(r["acked"] for r in self.conn.rows.values()))

    async def test_invalid_subset_stops_before_acquiring(self):
        for claims in ([3], [True], ["1"]):
            with self.assertRaisesRegex(ValueError, "invalid_ack_claim"):
                await self.db.ack_inbound(self.conn, [1], "shop", claims)
        self.assertEqual(self.conn.queries, [])

    async def test_unknown_ids_remain_noop(self):
        self.assertEqual(await self.db.ack_inbound(
            self.conn, [99], "shop", [99]), (0, []))

    async def test_inbox_remains_visible_without_mutation(self):
        class InboxConnection(AckConnection):
            async def fetch(self, sql, limit, project):
                self.queries.append(sql)
                assert "project is null or project = $2" in sql
                return [{"id": 3, "body": "sample", "project": None,
                         "received_at": datetime(2026, 1, 1)}]

        conn = InboxConnection()
        for project in ("shop", "blog", None):
            pending = await self.db.pending_inbound(conn, project)
            self.assertEqual([row["id"] for row in pending], [3])
        self.assertIsNone(conn.rows[3]["project"])
        self.assertFalse(conn.rows[3]["acked"])
        self.assertTrue(all(sql.startswith("select") for sql in conn.queries))

    async def test_competing_claims_have_one_winner_in_transaction_model(self):
        results = await asyncio.gather(
            self.db.ack_inbound(self.conn, [3], "shop", [3]),
            self.db.ack_inbound(self.conn, [3], "blog", [3]))
        self.assertCountEqual(results, [(1, []), (0, [3])])
        self.assertIn(self.conn.rows[3]["project"], ("shop", "blog"))

    async def test_handler_forwards_claim_and_preserves_partial_409(self):
        # Compile only the handler: importing main would initialize real clients.
        tree = ast.parse(Path(__file__).with_name("main.py").read_text())
        handler = next(n for n in tree.body
                       if isinstance(n, ast.AsyncFunctionDef) and n.name == "handle_ack")
        web = types.SimpleNamespace(Request=object, Response=object,
                                    json_response=lambda body, status=200: (status, body))
        namespace = {"web": web, "authorized": lambda request: True,
                     "parse_ack": parse_ack, "db": self.db}
        exec(compile(ast.Module(body=[handler], type_ignores=[]), "ack_handler", "exec"),
             namespace)

        class Request:
            app = {"pool": self.conn}
            payload = {"ids": [1, 2, 3], "project": "shop",
                       "claim_unaddressed": {"ids": [3]}}

            async def json(self):
                return self.payload

        request = Request()
        status, body = await namespace["handle_ack"](request)
        self.assertEqual((status, body["acked"], body["rejected"]), (409, 2, [2]))
        self.assertEqual(body["error"], "ack_rejected")
        self.assertEqual(self.conn.rows[3]["project"], "shop")
        request.payload = {"ids": [3], "project": "blog",
                           "claim_unaddressed": {"ids": [99]}}
        status, body = await namespace["handle_ack"](request)
        self.assertEqual((status, body), (400, {"error": "invalid_ack_claim"}))


class TestInboundReplyText(unittest.TestCase):
    def test_names_the_project_when_the_answer_is_addressed(self):
        text = inbound_reply_text("shop")
        self.assertIn("shop", text)

    def test_asks_for_a_reply_when_the_address_is_unknown(self):
        # Владелец должен узнать про промах сразу, а не через день ожидания.
        text = inbound_reply_text(None)
        self.assertIn("реплаем", text.lower())


class TestShowKind(unittest.TestCase):
    """Показ: картинка построенного экрана владельцу.

    Заведён под класс дефектов, который не ловит ни тест, ни сверка со спекой —
    13% замера: непонятный онбординг, два ряда одинаковых кнопок, пропавшая
    подсказка. Их видно и только видно.
    """

    def test_show_is_a_valid_kind(self):
        ok, why = core.validate_notify(
            {"kind": "show", "project": "shop", "text": "экран корзины"}
        )

        self.assertTrue(ok, why)

    def test_show_asks_for_an_answer(self):
        # Показ бессмыслен без ответа: подсказка про реплай обязана быть.
        body = core.outbound_text("show", "shop", "экран корзины")

        self.assertIn(core.REPLY_HINT, body)

    def test_photos_must_be_base64(self):
        ok, why = core.validate_notify(
            {"kind": "show", "project": "shop", "text": "экран", "photos": ["не base64!!"]}
        )

        self.assertFalse(ok)

    def test_empty_photo_list_is_refused(self):
        # Пустой список — признак того, что отправитель собирался приложить
        # картинку и не приложил; молча отправлять текст в таком случае нельзя.
        ok, _ = core.validate_notify(
            {"kind": "show", "project": "shop", "text": "экран", "photos": []}
        )

        self.assertFalse(ok)

    def test_too_many_photos_are_refused(self):
        shot = base64.b64encode(b"x").decode()
        ok, why = core.validate_notify(
            {"kind": "show", "project": "shop", "text": "экран",
             "photos": [shot] * (core.MAX_PHOTOS + 1)}
        )

        self.assertFalse(ok)
        self.assertIn("альбом", why)

    def test_oversized_photo_is_refused(self):
        # Мегабайты в «скриншоте» означают, что шлют запись экрана или дамп.
        big = base64.b64encode(b"x" * (core.MAX_PHOTO_BYTES + 1)).decode()
        ok, _ = core.validate_notify(
            {"kind": "show", "project": "shop", "text": "экран", "photos": [big]}
        )

        self.assertFalse(ok)

    def test_message_without_photos_still_works(self):
        ok, _ = core.validate_notify({"kind": "block", "project": "shop", "text": "готово"})

        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()

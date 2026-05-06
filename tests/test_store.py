from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from strawpoll_api.store import PollStore, ValidationError


class PollStoreTests(unittest.TestCase):
    def test_create_poll_trims_input_and_starts_votes_at_zero(self) -> None:
        store = PollStore(":memory:")

        poll = store.create_poll("  Best editor?  ", [" Vim ", "VS Code"])

        self.assertEqual("Best editor?", poll["question"])
        self.assertEqual(["Vim", "VS Code"], [option["text"] for option in poll["options"]])
        self.assertEqual([0, 0], [option["votes"] for option in poll["options"]])

    def test_vote_increments_only_the_selected_option(self) -> None:
        store = PollStore(":memory:")
        poll = store.create_poll("Tabs or spaces?", ["Tabs", "Spaces"])
        selected = poll["options"][1]["id"]

        updated = store.vote(poll["id"], selected)

        self.assertEqual([0, 1], [option["votes"] for option in updated["options"]])

    def test_poll_data_persists_to_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            database = str(Path(tmpdir) / "polls.sqlite3")
            first_store = PollStore(database)
            poll = first_store.create_poll("Deploy target?", ["Fly.io", "Render"])
            first_store.close()

            second_store = PollStore(database)
            loaded = second_store.get_poll(poll["id"])
            second_store.close()

        self.assertEqual(poll["id"], loaded["id"])
        self.assertEqual("Deploy target?", loaded["question"])

    def test_rejects_duplicate_options(self) -> None:
        store = PollStore(":memory:")

        with self.assertRaises(ValidationError):
            store.create_poll("Same option?", ["Python", " python "])


if __name__ == "__main__":
    unittest.main()

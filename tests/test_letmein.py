"""Who can use the door command. Run: python3 -m unittest discover tests"""

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

FOLDER = Path(__file__).resolve().parents[1] / "chatbot" / "commandcenter"


def load():
    """The command without the bot around it, which needs Redis."""
    parts = {name: types.ModuleType(name) for name in ("cc", "cc.commands", "cc.command", "cc.eventpackage", "requests")}
    parts["cc"].__path__ = parts["cc.commands"].__path__ = []
    parts["cc.command"].Command = type("Command", (), {})
    parts["cc.eventpackage"].EventPackage = object
    parts["requests"].post = mock.Mock(return_value=mock.Mock(status_code=200))
    parts["requests"].get = mock.Mock()
    with mock.patch.dict(sys.modules, parts):
        spec = importlib.util.spec_from_file_location("cc.commands.letmein", FOLDER / "commands" / "letmein.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module, parts["requests"]


class Door(unittest.TestCase):
    def ask(self, sender, *words):
        module, web = load()
        with mock.patch.dict("os.environ", {"YAKKO_URL": "http://door.test", "YAKKO_API_KEY": "k"}):
            command = module.LetMeInCommand()
        pack = types.SimpleNamespace(sender=sender, body=["$letmein", *words])
        return command.run(pack), web

    def test_a_club_account_opens_the_door(self):
        said, web = self.ask("@ada:cclub.cs.wmich.edu")
        self.assertEqual(said, "Door unlocked!")
        web.post.assert_called_once()

    def test_nobody_else_does(self):
        for sender in ("@ada:evil.org", "@ada:cclub.cs.wmich.edu.evil.org", "@ada:cclub.cs.wmich.edu:8448",
                       "@cclub.cs.wmich.edu:evil.org", "ada", "", None, "@:cclub.cs.wmich.edu"):
            for words in ((), ("sneaky",), ("log",), ("status",)):
                with self.subTest(sender=sender, words=words):
                    said, web = self.ask(sender, *words)
                    self.assertIn("Only accounts of the club server", said)
                    web.post.assert_not_called()
                    web.get.assert_not_called()


if __name__ == "__main__":
    unittest.main()

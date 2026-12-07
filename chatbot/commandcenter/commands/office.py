from ..command import Command
from ..eventpackage import EventPackage
import requests

# Talks to the office-presence container (same Docker compose network as the bot).

HELP_TEXT = """\
$office            who is in the club office
$office gear       club machines online and offline
$office count <n>  tell me the real head count
$office -r <mac>   show you by name when this device is here
$office -d <mac>   remove a device
$office -l         list your devices

Only registered devices show names. Everyone else is counted.
Find a MAC: Wi-Fi settings on a phone, ip link on Linux or macOS,
ipconfig /all on Windows. On a phone, use the address shown for the
club Wi-Fi."""

DOWN = "Office presence is down. Tell a sysadmin."


class OfficeCommand(Command):
    def __init__(self):
        super().__init__()
        self.name = "$office"
        self.help = "$office | Who is in the club office | $office help for more"
        self.author = "hellbacon, spacedog and krackentosh"
        self.last_updated = "December 2026"
        self.base_url = "http://office-presence:5001"
        self.timeout = 5

    def query(self, endpoint, data=None):
        url = "{}/{}".format(self.base_url, endpoint.lstrip("/"))
        if data:
            return requests.post(url, data=data, timeout=self.timeout)
        return requests.get(url, timeout=self.timeout)

    def run(self, event_pack: EventPackage):
        try:
            return self._run(event_pack)
        except requests.RequestException:
            return DOWN

    def _run(self, event_pack: EventPackage):
        nick = event_pack.sender.split(":")[0][1:]  # strip leading @ and :server
        args = event_pack.body[1:]

        if len(args) == 2 and args[0] == "-r":
            if self.query("reg", {"nick": nick, "mac": args[1]}).text == "success":
                return "Registered."
            return "Can't register that MAC. Check it, or it may be taken."
        if len(args) == 2 and args[0] == "-d":
            if self.query("dereg", {"nick": nick, "mac": args[1]}).text == "success":
                return "Removed."
            return "That MAC is not registered to you."
        if args == ["-l"]:
            r = self.query("list", {"nick": nick})
            if r.status_code != 200:
                return "You have no registered devices."
            return "Your devices: " + ", ".join(r.json())
        if len(args) == 2 and args[0] == "count":
            r = self.query("count", {"nick": nick, "count": args[1]})
            if r.status_code == 400:
                return "Usage: $office count <people here now>"
            return r.text
        if args == ["gear"]:
            r = self.query("gear")
            return r.text if r.status_code == 200 else DOWN
        if args:
            return HELP_TEXT

        r = self.query("plain")
        return r.text if r.status_code == 200 and r.text.strip() else DOWN

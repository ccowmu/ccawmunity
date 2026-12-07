from ..command import Command
from ..eventpackage import EventPackage
import requests

# Talks to the office-presence container (same Docker compose network as the bot).

HELP_TEXT = """\
$office - shows who is in the CClub office.
Names are opt-in: only members who register a device are shown by name.
Other people are only counted. The count is an estimate from the devices on
the office network. People whose devices are not on that network are not
seen, so the count learns from you: if it is wrong, send the real number.

Commands:
  $office              show who is in the office and for how long
  $office gear         show which club machines are online
  $office count <n>    tell the bot that <n> people are in the office now
  $office help         show this message
  $office -r <mac>     register a MAC address to your Matrix username
  $office -d <mac>     deregister a MAC address from your Matrix username
  $office -l           list MAC addresses registered to your username

Finding your MAC address:
  Linux/macOS:  ip link   or   ifconfig
  Windows:      ipconfig /all
  Android/iOS:  Settings > Wi-Fi > tap your network > Advanced
Phones often use a private address for each network. Register the address
that your phone shows for the office Wi-Fi.

MAC format: aa:bb:cc:dd:ee:ff  or  aa-bb-cc-dd-ee-ff
"""

DOWN = "The office presence service is not answering. Ask a sysadmin to check it."


class OfficeCommand(Command):
    def __init__(self):
        super().__init__()
        self.name = "$office"
        self.help = "$office | Shows who is in the CClub office | Usage: $office, $office help for full usage"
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
                return "Successfully registered!"
            return ("Something went wrong! Check that the MAC is valid, not already "
                    "registered, and not a club machine.")
        if len(args) == 2 and args[0] == "-d":
            if self.query("dereg", {"nick": nick, "mac": args[1]}).text == "success":
                return "Successfully deregistered!"
            return "Something went wrong! Make sure that MAC is registered to your username."
        if args == ["-l"]:
            r = self.query("list", {"nick": nick})
            if r.status_code != 200:
                return "No MAC addresses registered for: " + nick
            return "MAC addresses registered for {}: {}".format(nick, ", ".join(r.json()))
        if len(args) == 2 and args[0] == "count":
            r = self.query("count", {"nick": nick, "count": args[1]})
            if r.status_code == 400:
                return "Usage: $office count <number of people in the office now>"
            return r.text
        if args == ["gear"]:
            r = self.query("gear")
            return r.text if r.status_code == 200 else DOWN
        if args:
            return HELP_TEXT

        r = self.query("plain")
        return r.text if r.status_code == 200 and r.text.strip() else DOWN

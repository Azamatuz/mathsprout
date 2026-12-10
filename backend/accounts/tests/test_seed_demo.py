"""The demo account command: no password in the repository, local development only."""
import pytest
from django.core.management import CommandError, call_command

from accounts.models import User
from accounts.management.commands.seed_demo import DEMO_EMAIL

pytestmark = pytest.mark.django_db


def test_random_password_each_time(settings, capsys):
    settings.DEBUG = True
    call_command("seed_demo")
    first = capsys.readouterr().out
    call_command("seed_demo")
    second = capsys.readouterr().out
    assert DEMO_EMAIL in first and first != second      # a new password each run
    password = second.split(" / ")[1].split(" ")[0]
    assert User.objects.get(email=DEMO_EMAIL).check_password(password)


def test_password_option(settings):
    settings.DEBUG = True
    call_command("seed_demo", password="my-own-demo-pw")
    user = User.objects.get(email=DEMO_EMAIL)
    assert user.check_password("my-own-demo-pw") and user.children.count() == 2


def test_refuses_outside_development(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")

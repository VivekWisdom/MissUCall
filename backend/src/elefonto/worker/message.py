"""The AI when nobody answered: someone rang another account, and chose to talk to the AI instead.

The one on the line is the caller, and "the user" is whoever was rung, who gets the recap. The same
checks for a stop and an emergency run as on every call. Different is only how it starts: nobody
has to be asked or fetched, and no cloned voice speaks.
"""

from dataclasses import replace
from functools import partial

from livekit.agents import JobContext

from .. import notify, store
from ..core import incoming, lines
from ..core.flow import Flow
from ..core.language import OFFERED, Language
from ..core.recap import Recap
from ..core.rules import Person
from ..sarvam import voice
from .agent import SPOKEN_FIRST, Call
from .clips import Clips

THEY_RANG = """

This call is different: {person} rang {user}, who didn't answer. If they have a message, take it, \
say that you will pass it on, and ask nothing about it. Otherwise chat as above. Never say why \
{user} didn't answer, where {user} is or when {user} can be reached: you don't know."""


def on_the_line(caller: store.User, theirs: Person, known_as: Person) -> Person:
    """Who the AI talks to. `theirs` is the caller's row about the one they rang, and `known_as` is
    the row in that one's space. From it comes nothing that the AI could say aloud: not the name
    they gave the caller, nor who the caller is to them."""
    # In the language of their own screens. English is only where those start.
    chosen = Language(caller.language)
    if chosen is Language.ENGLISH or chosen not in OFFERED:
        chosen = Language(theirs.language)
    return replace(
        known_as,
        name=caller.name,
        relation="friend or relative",
        language=chosen,
        age_group=None,
        translate_calls=False,
        mood_enabled=False,  # they were never told of a mood note
    )


class MessageCall(Call):
    ended_well = notify.Kind.RANG

    def __init__(self, ctx: JobContext, record: store.Call, person: Person) -> None:
        super().__init__(ctx, record, [], [], person)  # nothing from earlier calls
        self.flow = Flow(may_chat=person.may_chat, for_message=True)

    def instructions(self) -> str:
        return super().instructions() + THEY_RANG.format(
            person=self.person.name, user=self.user_name
        )

    def lines_to_speak(self) -> Clips:
        texts = lines.message_lines(self.user_name, self.language)
        return Clips(
            {
                line: partial(
                    voice.companion_clip, self.sarvam, texts[line], self.language, self.pace
                )
                for line in dict.fromkeys((*SPOKEN_FIRST, *texts))
            }
        )

    def shown(self, found: Recap) -> Recap:
        return incoming.may_see(found, self.record.person)

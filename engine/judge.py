"""Ask Sarvam Prism whether one clause backs up one spoken promise."""

from dataclasses import dataclass

THRESHOLD = 0.9

RELATIONS = {
    "supports": "The clause confirms the promise",
    "contradicts": "The clause says something that cannot be true if the promise is true",
    "silent": "The clause does not address the promise",
}


@dataclass(frozen=True)
class Judgement:
    relation: str
    probability: float

    @property
    def is_certain(self) -> bool:
        return self.probability >= THRESHOLD


def compare(client, promise: str, clause: str) -> Judgement:
    response = client.decisions.create(
        model="sarvam-prism",
        state={"spoken_promise": promise, "written_clause": clause},
        questions={
            "relation": {
                "type": "choice",
                "instructions": "How does the written clause relate to the spoken promise?",
                "criteria": RELATIONS,
            }
        },
    )
    answer = response.answers["relation"]
    # Use the option's own probability. `answer.confidence` is rescaled and reads lower.
    return Judgement(answer.choice, answer.probabilities[answer.choice])

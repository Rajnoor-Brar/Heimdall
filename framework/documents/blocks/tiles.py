"""A tiles block's data (round 43 P5.1, today's `facts_of`): the set's tiles and its facts, None when it has neither."""


def fill(block, section, inputs):
    if not (inputs.tiles or inputs.facts):
        return None
    return {"tiles": list(inputs.tiles), "facts": list(inputs.facts)}

"""A tools block's data (round 57 P1.1, V210): what each tool was given, as the report read it from its sources'
records (Inputs.cards, by the block's id: model.Card a tool and source); None when the caller read none."""


def fill(block, section, inputs):
    return list(inputs.cards.get(block.id) or []) or None

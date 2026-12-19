"""A table block's data (round 43 P5.1): the items of its table, by id (Inputs.tables: a table, a ranking, the texts
under them); None when the set has none."""


def fill(block, section, inputs):
    return list(inputs.tables.get(block.table) or []) or None

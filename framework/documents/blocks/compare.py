"""A compare block's data (round 57 P1.1): a compare figure's pages as the report placed them (Inputs.grids, by the
block's id: model.Grid an errand and figure); None when the caller placed none."""


def fill(block, section, inputs):
    return list(inputs.grids.get(block.id) or []) or None

"""A prose block's data (round 43 P5.1): its section's templates' fields (Inputs.fields); None when the caller gave none
for the section (a finding with no numbers to say is left out)."""


def fill(block, section, inputs):
    key = section.id if section is not None else block.id
    return inputs.fields.get(key)

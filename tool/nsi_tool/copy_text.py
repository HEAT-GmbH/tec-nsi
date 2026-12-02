"""Presentation punctuation for existing local documents and public snapshot text."""


def clean(value):
    if isinstance(value, str):
        return (value.replace(' \u2014 ', ': ').replace(' \u2013 ', ', ')
                .replace('\u2014', ': ').replace('\u2013', '-')
                .replace('Human or Claude review', 'Reviewer check (human)'))
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    return value

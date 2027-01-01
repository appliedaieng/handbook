"""Export Handbook chapters to the site repo as Starlight pages.

Usage: python tools/export_site.py ../site/src/content/docs/handbook

Each chapter folder with a site.json is exported: the README becomes the page body
(title line, draft note and "Prepares you for" line removed, headings renamed as
site.json says), and site.json becomes the frontmatter. A Questions section and a
Sources section are added at the end. Standard library only.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://appliedaiengineer.ai'
REPO = 'https://github.com/appliedaieng/handbook'
COLAB = 'https://colab.research.google.com/github/appliedaieng/handbook/blob/main/chapters/{folder}/notebook.ipynb'


def colab_url(folder):
    """The chapter's Colab link, if it has a notebook (tools/make_notebooks.py)."""
    return COLAB.format(folder=folder) if (ROOT / 'chapters' / folder / 'notebook.ipynb').exists() else None


def repo_note(folder):
    tree = f"[the Handbook repo]({REPO}/tree/main/chapters/{folder})"
    if colab_url(folder):
        return f"*Run it in your browser with the [Colab notebook]({colab_url(folder)}), nothing to install, or clone {tree}.*"
    return f"*The code and data are in {tree}.*"


def yaml_str(v):
    return json.dumps(v, ensure_ascii=False)


def out_has_heading(out):
    return any(l.startswith('## ') for l in out)


def body_from_readme(text, meta, folder):
    lines = text.splitlines()
    assert lines[0].startswith('# '), 'README must start with its title'
    out, skip_para = [], False
    for i, line in enumerate(lines[1:], 1):
        if line.startswith('> **Draft, not published.**') or line.startswith('> Numbers come from Handbook 1.1'):
            continue
        if re.match(r'^\*Prepares you for .*\*$', line.strip()):
            continue
        if not out_has_heading(out) and line.strip() and not line.startswith(('#', '>', '*', '|', '`')):
            continue  # the README's opening summary: the site shows `lead` from site.json instead
        out.append(line)
    body = '\n'.join(out).strip('\n') + '\n'
    for old, new in meta.get('renames', {}).items():
        assert old in body, f'{folder}: heading not found: {old}'
        body = body.replace(old + '\n', new + '\n', 1)
    for head, para in meta.get('insert_after', {}).items():
        assert head in body, f'{folder}: heading not found: {head}'
        body = body.replace(head + '\n', head + '\n\n' + para + '\n', 1)
    # The site shows the tested date and models in the chapter header, so drop the
    # README's own 'Last tested' section rather than show it twice.
    body = re.sub(r'\n## (?:\d+\.\s*)?Last tested\s*\n[\s\S]*?(?=\n## |\Z)', '\n', body, flags=re.I)
    run = re.search(r'^## (\d+\. )?Run it\n', body, re.M)
    if run:
        body = body[:run.end()] + '\n' + repo_note(folder) + '\n' + body[run.end():]
    # end matter
    sign = 'Written by the editors.'
    body = body.replace('\n' + sign + '\n', '\n')
    body = link_chapters(body, meta['chapter'])
    url = f"{SITE}/handbook/{meta['slug']}/"
    faq = '\n'.join(f"**{x['q']}**  \n{x['a']}\n" for x in meta['faq'])
    body += (f"\n## Questions\n\n{faq}\n"
             f"## Sources and how to cite\n\n"
             f"Every number on this page comes from this chapter's folder in the Handbook repo "
             f"([`chapters/{folder}`]({REPO}/tree/main/chapters/{folder})): data, seeds, solutions and results, "
             f"rerun on the date at the top. "
             f"Text CC BY 4.0, code MIT.\n\n"
             f"**Cite this chapter:** appliedaiengineer.ai editors ({meta['tested'][:4]}). "
             f"\"{meta['title']}.\" *The appliedaiengineer.ai Handbook*, chapter {meta['chapter']}. {url}\n\n"
             f"{sign}\n")
    return body


def link_chapters(body, own):
    """Link the first mention of each other live chapter ("chapter 1.1") to its page,
    outside code, headings, quotes and tables, so readers and search engines can follow it."""
    live = {}
    for f in ROOT.glob('chapters/*/site.json'):
        m = json.loads(f.read_text())
        live[m['chapter']] = f"/handbook/{m['slug']}/"
    done, out, fence = {own}, [], False
    for line in body.split('\n'):
        if line.startswith('```'):
            fence = not fence
        if fence or line.startswith(('#', '>', '|', '    ')):
            out.append(line)
            continue
        def sub(m):
            no = m.group(2)
            if no in done or no not in live:
                return m.group(0)
            done.add(no)
            return f"[{m.group(0)}]({live[no]})"
        parts = re.split(r'(`[^`]*`|\[[^\]]*\]\([^)]*\))', line)  # leave inline code and links alone
        out.append(''.join(x if i % 2 else re.sub(r'\b([Cc]hapter) (\d\.\d)\b', sub, x) for i, x in enumerate(parts)))
    return '\n'.join(out)


def frontmatter(meta, words, colab=None):
    fm = {
        'title': meta['title'], 'description': meta['description'],
        'chapter': meta['chapter'], 'part': meta['part'], 'lead': meta['lead'],
        'answer': meta['answer'], 'learn': meta['learn'], 'need': meta['need'],
        'tested': meta['tested'], 'models': meta['models'], 'faq': meta['faq'],
        'words': words, 'sidebar': {'label': f"{meta['chapter']} {meta['title']}", 'order': meta['order']},
    }
    if colab:
        fm['colab'] = colab
    out = ['---']
    for k, v in fm.items():
        out.append(f'{k}: {yaml_str(v)}')
    out.append('---')
    return '\n'.join(out) + '\n\n'


def main(dest, only=()):
    dest = Path(dest)
    for meta_file in sorted(ROOT.glob('chapters/*/site.json')):
        folder = meta_file.parent.name
        if only and not any(folder.startswith(o) for o in only):
            continue
        meta = json.loads(meta_file.read_text())
        body = body_from_readme((meta_file.parent / 'README.md').read_text(), meta, folder)
        words = len(re.findall(r"[A-Za-z0-9'%$.]+", body))
        target = dest / (meta['slug'] + '.md')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(frontmatter(meta, words, colab_url(folder)) + body)
        print(f'{folder} -> {target} ({words} words)')


if __name__ == '__main__':
    # Usage: export_site.py <site docs dir> [chapter prefix ...], e.g. 2.1 to export one chapter only
    main(sys.argv[1], tuple(sys.argv[2:]))

import os
import sys
import re
import frontmatter
import markdown
from flask import Flask, render_template, abort
from datetime import datetime

# 1. Set BASE_DIR directly to the api/ directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

# 2. Import directly from data.projects
from data.projects import projects

# 3. Explicitly pass base paths to Flask
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static')
)

POSTS_DIR = os.path.join(BASE_DIR, 'writeups')

MARKDOWN_EXTENSIONS = [
    'fenced_code',
    'codehilite',
    'tables',
    'toc',
    'attr_list',
    'md_in_html',
]

@app.context_processor
def inject_globals():
    return {
        "current_year": datetime.now().year
    }

def extract_description(content):
    """Use the first prose paragraph as a card description."""
    paragraphs = re.findall(r'(?ms)^(?!#)(.*?\S)\s*(?:\n\s*\n|\Z)', content)
    for paragraph in paragraphs:
        description = re.sub(r'[*_`~]', '', paragraph).strip()
        if description:
            return description.replace('\n', ' ')
    return ''

def read_post(filepath, slug):
    post = frontmatter.load(filepath)
    challenge_details = post.get('challengeDetails', {})
    description = (
        post.get('description')
        or post.get('summary')
        or extract_description(post.content)
    )
    return {
        'slug': slug,
        'title': post.get('title') or slug.replace('-', ' ').title(),
        'date': post.get('date', ''),
        'category': (
            post.get('category')
            or challenge_details.get('category')
            or 'Uncategorized'
        ),
        'tags': post.get('tags', []),
        'description': description,
        'content': post.content,
        'metadata': post.metadata,
        'challenge_details': challenge_details,
    }

def load_posts():
    """Read every Markdown writeup and derive its display data."""
    posts = []
    for filename in sorted(os.listdir(POSTS_DIR)):
        if filename.endswith('.md'):
            posts.append(read_post(
                os.path.join(POSTS_DIR, filename),
                filename[:-3],
            ))
    return sorted(posts, key=lambda post: str(post['date']), reverse=True)

@app.route('/')
def index():
    posts = load_posts()
    return render_template(
        "index.html",
        projects=projects[:4],
        writeups=posts[:3],
    )

@app.route('/writeups/<slug>')
def post(slug):
    if slug != os.path.basename(slug) or slug in {'.', '..'}:
        abort(404)
    filepath = os.path.join(POSTS_DIR, f"{slug}.md")
    if not os.path.exists(filepath):
        abort(404)

    post = read_post(filepath, slug)
    html_content = markdown.markdown(
        post['content'],
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs={
            'codehilite': {
                'guess_lang': False,
                'css_class': 'highlight',
            },
        },
    )
    return render_template('post.html', post=post, content=html_content)

@app.route("/writeups")
def writeups():
    posts = load_posts()
    return render_template(
        "writeups/writeup-page.html",
        posts=posts
    )

@app.route("/projects")
def projects_page():
    return render_template(
        "projects/projects-page.html",
        projects=projects,
    )

@app.route("/projects/<slug>")
def project_detail(slug):

    project = next(
        (
            project
            for project in projects
            if project["slug"] == slug
        ),
        None
    )

    if project is None:
        abort(404)

    return render_template(
        "projects/project-detail.html",
        project=project
    )

@app.route("/resume")
def resume():
    ...

@app.route("/contact")
def contact():
    ...

if __name__ == '__main__':
    app.run(debug=True)

# coding=utf-8
"""
Generate profile README files (Markdown) and Website (HTML).
Reads content.json (papers), static.json (profile), homepage.json (projects) and news.json.
Links external style.css and script.js.
"""

import json
import os
import re
from datetime import date
from html import escape
from urllib.parse import quote

# --- 全局配置 ---
DEFAULT_STARS = True  # 默认是否显示 GitHub Stars


def qs(s, safe="") -> str:
    out = quote(s, safe=safe)
    return out.replace("-", "%20")


# ----------------------------
# 2. Badge 类定义 (用于 Markdown)
# ----------------------------
class Badge(object):
    def __init__(self, id, label, badge_url, url):
        self.id, self.label, self.badge_url, self.url = id, label, badge_url, url

    def to_markdown(self) -> str:
        return f"[![{self.label}]({self.badge_url})]({self.url})"


class Project(Badge):
    def __init__(self, id, url):
        super().__init__(
            id,
            "Project",
            f"https://img.shields.io/badge/🌐%20%20Project-{qs(id)}-blue.svg",
            url,
        )


class ArXiv(Badge):
    def __init__(self, id):
        super().__init__(
            id,
            "arXiv",
            f"https://img.shields.io/badge/Arxiv-{id}-b31b1b.svg?logo=arXiv",
            f"https://arxiv.org/abs/{id}",
        )


class Publish(Badge):
    def __init__(self, id, url, publisher="conference"):
        prefix = "🏛  Conference"
        if publisher.lower() == "journal":
            prefix = "📗  Journal"
        elif publisher.lower() == "report":
            prefix = "📖  Report"
        super().__init__(
            id,
            "Conference",
            f"https://img.shields.io/badge/{qs(prefix)}-{qs(id)}-green.svg",
            url,
        )


class GitHub(Badge):
    def __init__(self, repo, stars=None, not_finished=False):
        label = "GitHub"
        id = "Code (Coming Soon)" if not_finished else "Code"
        self.stars = stars if stars is not None else DEFAULT_STARS
        self.stars = self.stars and not not_finished
        super().__init__(
            id,
            label,
            f"https://img.shields.io/badge/{qs(id)}-{label}-181717.svg?logo=GitHub",
            f"https://github.com/{repo}",
        )
        self.repo = repo

    def to_markdown(self) -> str:
        base = super().to_markdown()
        return base + (
            f"\n![GitHub Stars](https://img.shields.io/github/stars/{self.repo})"
            if self.stars
            else ""
        )


class HuggingFace(Badge):
    def __init__(self, repo, id="HuggingFace", model=False, space=False, dataset=False):
        super().__init__(id, "HuggingFace", None, None)
        self.repo, self.model, self.space, self.dataset = repo, model, space, dataset

    def to_markdown(self) -> str:
        items = []
        if self.model:
            items.append(
                f"[![HuggingFace Model](https://img.shields.io/badge/🤗-HuggingFace-FFD21E.svg)](https://huggingface.co/{self.repo})"
            )
        if self.space:
            items.append(
                f"[![HuggingFace Space](https://img.shields.io/badge/🤗-HuggingFace%20Space-FFD21E.svg)](https://huggingface.co/spaces/{self.repo})"
            )
        if self.dataset:
            items.append(
                f"[![HuggingFace Dataset](https://img.shields.io/badge/🤗-HuggingFace%20Dataset-FFD21E.svg)](https://huggingface.co/datasets/{self.repo})"
            )
        return "\n".join(items) if items else ""


class ModelScope(Badge):
    def __init__(self, repo, id="ModelScope", model=True, studio=False, dataset=False):
        super().__init__(id, "ModelScope", None, None)
        self.repo, self.model, self.studio, self.dataset = repo, model, studio, dataset

    def to_markdown(self) -> str:
        items = []
        if self.model:
            items.append(
                f"[![ModelScope](https://img.shields.io/badge/👾-ModelScope-604DF4.svg)](https://modelscope.cn/models/{self.repo})"
            )
        if self.studio:
            items.append(
                f"[![ModelScope Studio](https://img.shields.io/badge/👾-ModelScope%20Studio-604DF4.svg.svg)](https://modelscope.cn/studios/{self.repo})"
            )
        if self.dataset:
            items.append(
                f"[![ModelScope Dataset](https://img.shields.io/badge/👾-ModelScope%20Dataset-604DF4.svg.svg)](https://modelscope.cn/datasets/{self.repo})"
            )
        return "\n".join(items) if items else ""


def create_badge(badge_type: str, **kwargs) -> Badge:
    badge_type = badge_type.lower()
    mapping = {
        "project": Project,
        "arxiv": ArXiv,
        "publish": Publish,
        "github": GitHub,
        "huggingface": HuggingFace,
        "modelscope": ModelScope,
    }
    return mapping[badge_type](**kwargs) if badge_type in mapping else None


def featured_news(news):
    return sorted((item for item in news if "featured" in item), key=lambda item: item["featured"])


def news_date(value, zh):
    if len(value) == 7:
        month = date.fromisoformat(value + "-01")
        return f"{month.year}年{month.month}月" if zh else month.strftime("%b %Y")
    day = date.fromisoformat(value)
    return f"{day.year}年{day.month}月{day.day}日" if zh else day.strftime("%b %d, %Y").replace(" 0", " ")


def generate_markdown(static_data, content_data, news, locale, output_file):
    lines = []
    suffix = "_zh" if locale == "zh" else ""
    s = static_data

    lines.append(f"# {s['hero']['title']}\n")
    link_md = "README_zh.md" if locale == "en" else "README.md"
    label_md = "中文阅读" if locale == "en" else "For English"
    lines.append(f"[{label_md}]({link_md})\n")

    lines.append(f"# 👋 {s['nav']['home']}\n")
    lines.append(f"{s['hero']['desc']}\n")
    lines.append(f"{s['hero']['intro']}\n")
    for d in s["hero"]["domains"]:
        lines.append(f"- {d}")
    lines.append(f"\n{s['hero']['outro']}\n")
    lines.append("---\n")
    lines.append(f"{s['welcome']}\n")

    lines.append(f"# 🔈 {s['news']['title']}\n")
    def news_line(item):
        name = item.get("name_" + locale, item["name"])
        url = item["url"]
        title = f"[**{name}**]({url})" if not url.startswith("#") else f"**{name}**"
        return f"- {news_date(item['date'], locale == 'zh')} – {title} {item[locale]}"

    lines.extend(news_line(item) for item in featured_news(news))
    archive = "全部动态" if locale == "zh" else "All news"
    lines.append(f"\n<details>\n<summary>{archive} ({len(news)})</summary>\n")
    lines.extend(news_line(item) for item in news)
    lines.append("\n</details>\n")

    lines.append(f"# 🔧 {s['tech']['title']}\n")
    badge_order = ["project", "publish", "arxiv", "github", "huggingface", "modelscope"]

    for topic in content_data:
        t_title = topic.get(f"title{suffix}")
        t_intro = topic.get(f"intro{suffix}")
        if not t_title:
            continue

        lines.append(f"## {topic['icon']} {t_title}\n")
        lines.append(f"{t_intro}\n<br><br>\n")

        for paper in topic.get("papers", []):
            if not paper.get("title"):
                continue
            lines.append(f"### {paper['title']}\n")
            for b_type in badge_order:
                if b_type in paper:
                    badge_obj = create_badge(b_type, **paper[b_type])
                    if badge_obj:
                        lines.append(badge_obj.to_markdown())
            p_intro = paper.get(f"intro{suffix}", "")
            lines.append(f"\n{p_intro}\n<br><br>\n")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"✅ Generated Markdown: {output_file}")


def on_homepage(paper, popular_repos):
    """Include recent acceptances and high-star repositories alongside featured reports."""
    venue = paper.get("publish", {}).get("id", "")
    year = re.search(r"\b(20\d{2})\b", venue)
    return (bool(year and int(year[1]) >= 2025)
            or paper.get("github", {}).get("repo") in popular_repos
            or paper.get("homepage", False))


def paper_item(paper, zh):
    title = re.sub(r"^[^a-zA-Z0-9]+", "", paper["title"])
    if "short_name" in paper:
        title = paper["short_name"] + " · " + title
    venue = ""
    publication = paper.get("publish")
    if publication:
        label = escape(publication["id"])
        url = publication["url"]
        venue = f'<a class="venue" href="{escape(url)}">{label}</a>' if url else f'<span class="venue">{label}</span>'
    links = []
    if "arxiv" in paper:
        links.append(("arXiv", "https://arxiv.org/abs/" + paper["arxiv"]["id"]))
    if "project" in paper:
        links.append(("主页" if zh else "Project", paper["project"]["url"]))
    github = paper.get("github")
    if github and not github.get("not_finished"):
        links.append(("代码" if zh else "Code", "https://github.com/" + github["repo"]))
    for key, label, base in [
        ("huggingface", "Hugging Face", "https://huggingface.co/"),
        ("modelscope", "ModelScope", "https://modelscope.cn/models/"),
    ]:
        if key in paper:
            prefix = "datasets/" if paper[key].get("dataset") else ""
            links.append((label, base + prefix + paper[key]["repo"]))
    links.extend(paper.get("demos", {}).items())
    resources = " ".join(f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in links)
    return f'<li><span>{escape(title)}</span><div>{venue} {resources}</div></li>'


def research_index(topics, home, zh):
    topics = {t["title"]: t for t in topics}
    groups = []
    for title in home["research"]:
        topic = topics[title]
        label = topic["title_zh" if zh else "title"]
        papers = "\n".join(paper_item(p, zh) for p in topic["papers"]
                           if on_homepage(p, home["repos_over_200_stars"]))
        groups.append(f"""<details>
          <summary>{escape(label)}<span aria-hidden="true"></span></summary>
          <ul class="papers">{papers}</ul>
        </details>""")
    return "\n".join(groups)


def generate_html(static_data, content_data, home, locale, output_file):
    zh = locale == "zh"
    def tr(en, cn):
        return cn if zh else en

    title = static_data["hero"]["title"]
    nav = static_data["nav"]
    projects = tr("Projects", "精选项目")
    news = static_data["news"]["title"]
    research = tr("Research", "研究方向")
    visitor_map = home["visitor_map"]
    map_label = tr("Visitor Map", "访客地图")
    asset_version = "20261214"
    external = '<svg class="external" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M6 5h13v13"/></svg>'
    arrow = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12h19m-9-9 9 9-9 9"/></svg>'
    slides, switches = [], []
    for i, p in enumerate(home["projects"]):
        cover = p["cover"]
        image = f'assets/covers/{cover}.webp'
        name = p["name"]
        active = ' is-active' if i == 0 else ''
        state = '' if i == 0 else ' inert aria-hidden="true"'
        priority = 'high' if i == 0 else 'low'
        slides.append(f"""<article class="slide{active}" id="{cover}"{state}>
          <img class="scene" src="{image}" alt="{p.get('alt_' + locale, '')}" fetchpriority="{priority}">
          <div class="copy">
            <h2>{name}</h2>
            <p>{escape(p[locale])}</p>
            <a class="visit" href="{p['url']}" aria-label="{tr('View project', '项目主页')} · {name}">{tr('View project', '项目主页')}{external}</a>
          </div>
        </article>""")
        prefix, separator, short_name = name.partition("-")
        switches.append(f"""<a href="{p['url']}" aria-controls="{cover}" aria-label="{name}" class="choice{active}">
              <span>{prefix}{separator}</span>{short_name}</a>""")
    def story(item):
        name = item.get("name_" + locale, item["name"])
        detail = escape(item[locale])
        icon = arrow if item["url"].startswith("#") else external
        return f"""<li><a href="{escape(item['url'])}">
          <time datetime="{item['date']}">{news_date(item['date'], zh)}</time>
          <span><strong>{escape(name)}</strong> {detail}</span>{icon}</a></li>"""

    stories = home["news"]
    highlights = "".join(story(item) for item in featured_news(stories))
    years = sorted({item["date"][:4] for item in stories}, reverse=True)
    filters = "".join(f'<button data-year="{year}" aria-pressed="false">{year}</button>' for year in years)
    archive = "".join(story(item) for item in stories)

    description = tr("At Alibaba AMAP CV Lab, we study how machines see the world, model it in 3D and act in it.",
                     "高德视觉技术中心研究如何让机器感知物理世界、重建三维空间，并在其中自主行动。")
    page = f"""<!doctype html>
<html lang="{tr('en','zh-CN')}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{description}">
  <link rel="icon" type="image/png" href="profile/assets/amap-cvlab.png">
  <link rel="alternate" hreflang="en" href="index.html">
  <link rel="alternate" hreflang="zh" href="index.zh.html">
  <link rel="preload" href="assets/fonts/outfit.ttf" as="font" type="font/ttf" crossorigin>
  <link rel="stylesheet" href="style.css?v={asset_version}">
  <script defer src="assets/vendor/gsap.min.js"></script>
  <script defer src="assets/vendor/ScrollTrigger.min.js"></script>
  <script defer src="script.js?v={asset_version}"></script>
</head>
<body id="top">
  <header id="about">
    <h1><a href="#top"><img src="profile/assets/amap-cvlab.png" width="200" height="200" alt="">{title}</a></h1>
    <nav id="navigation" aria-label="{tr('Main navigation','主导航')}">
      <a href="#projects">{projects}</a>
      <a href="#news">{news}</a>
      <a href="#tech">{research}</a>
      <a href="https://github.com/amap-cvlab">GitHub {external}</a>
    </nav>
    <a class="language" href="{nav['lang_link']}" lang="{tr('zh','en')}">{nav['lang_label']}</a>
    <button class="menu" hidden aria-controls="navigation" aria-expanded="false" aria-label="{tr('Menu','菜单')}">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 8h20M2 16h20"/></svg>
    </button>
  </header>
  <main>
    <section id="projects" aria-label="{projects}" aria-roledescription="{tr('carousel','轮播')}">
      <div class="stage">
        {"".join(slides)}
        <div class="carousel-nav">
          <div class="choices" role="group" aria-label="{tr('Select a project','选择项目')}">
            {"".join(switches)}
          </div>
          <div class="controls" hidden>
            <button class="rotate" data-play="{tr('Play slideshow','自动轮播')}" data-pause="{tr('Pause slideshow','暂停轮播')}">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path class="pause" d="M7 3v18M17 3v18"/><path class="play" d="M5 2 21 12 5 22Z"/></svg>
            </button>
            <button class="previous" aria-label="{tr('Previous project','上一个项目')}">{arrow}</button>
            <button class="next" aria-label="{tr('Next project','下一个项目')}">{arrow}</button>
          </div>
        </div>
      </div>
      <div class="status" role="status"></div>
    </section>
    <section class="chapter" id="news" aria-labelledby="news-title">
      <h2 id="news-title">{news}</h2>
      <div>
        <ul class="highlights">{highlights}</ul>
        <details class="history">
          <summary>{tr('All news', '全部动态')} ({len(stories)})<span aria-hidden="true"></span></summary>
          <div class="years" role="group" aria-label="{tr('Filter by year', '按年份筛选')}" hidden>
            <button data-year="" aria-pressed="true">{tr('All', '全部')}</button>{filters}
          </div>
          <ul class="timeline" tabindex="0" aria-label="{tr('News archive','历史动态')}">{archive}</ul>
        </details>
      </div>
    </section>
    <section class="chapter" id="tech" aria-labelledby="research-title">
      <div class="intro">
        <h2 id="research-title">{research}</h2>
        <p>{description}</p>
        <figure>
          <video controls muted loop playsinline preload="none" width="960" height="540"
            aria-label="{tr('Robot manipulation and outdoor navigation','机械臂操作与户外导航')}"
            poster="assets/abot-world-preview.webp" src="assets/abot-world-preview.mp4"></video>
          <figcaption><a href="{home['projects'][0]['url']}">{tr('ABot-World-0.5 demo','ABot-World-0.5 演示视频')} {external}</a></figcaption>
        </figure>
      </div>
      <div class="areas">
        {research_index(content_data, home, zh)}
      </div>
    </section>
  </main>
  <footer id="footer">
    <span>© {stories[0]['date'][:4]} {title}
      <a class="visitor-map" href="{escape(visitor_map['url'])}" data-counter="{escape(visitor_map['counter'])}"
         title="{map_label}" aria-label="{map_label}" target="_blank" rel="noreferrer">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/><path d="M2 12h20"/>
        </svg>
      </a>
    </span>
    <a href="#top">{tr('Back to top','返回顶部')}{arrow}</a>
  </footer>
</body>
</html>
"""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Generated HTML: {output_file}")


if __name__ == "__main__":
    base_dir = "code" if os.path.exists("code") else "."

    def load_json(filename):
        path = os.path.join(base_dir, filename)
        if not os.path.exists(path):
            path = filename
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    content_data = load_json("content.json")
    static_data = load_json("static.json")

    home = load_json("homepage.json")
    news = load_json("news.json")

    if content_data and static_data and home and news:
        home["news"] = sorted(news, key=lambda item: item["date"], reverse=True)
        generate_markdown(static_data["en"], content_data, home["news"], "en", "README.md")
        generate_html(static_data["en"], content_data, home, "en", "index.html")
        generate_markdown(static_data["zh"], content_data, home["news"], "zh", "README_zh.md")
        generate_html(static_data["zh"], content_data, home, "zh", "index.zh.html")
        print("🎉 All files generated successfully!")
    else:
        print("❌ Error: Missing json files")

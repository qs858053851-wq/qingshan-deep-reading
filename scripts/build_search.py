#!/usr/bin/env python3
"""生成首页搜索用的 search.json（作者、副题、目录文字）。

只读 readings/ 里的解读封面与目录，不改动任何一篇解读。
用法：python3 scripts/build_search.py
入库新书后跑一次即可；没跑时，新书仍可按书名和分类搜到。
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

# 封面上作者名不全或缺失的，在这里补（只用于搜索，不写回解读）
AUTHOR_FIX = {
    "傲慢与偏见": "简·奥斯汀",
    "苏菲的世界": "乔斯坦·贾德",
    "欧洲与没有历史的人": "埃里克·沃尔夫",
    "枪炮病菌与钢铁": "贾雷德·戴蒙德",
    "文明的冲突与世界秩序的重建": "塞缪尔·亨廷顿",
    "克莱因壶": "冈岛二人",
    "我们": "扎米亚京",
    "焦虑的人": "弗雷德里克·巴克曼",
    "人类群星闪耀时": "斯蒂芬·茨威格",
    "人性的弱点": "戴尔·卡耐基",
    "学会提问": "尼尔·布朗",
    "北洋裂变：军阀与五四": "张鸣",
    "剑桥中国晚清史下卷 · 1870—1911年": "费正清、刘广京",
    "人间词话": "王国维",
    "被讨厌的勇气": "岸见一郎、古贺史健",
    "美丽新世界": "阿道司·赫胥黎",
    "窄门": "安德烈·纪德",
    "旅行的艺术": "阿兰·德波顿",
    "张居正大传": "朱东润",
    "庐山会议实录": "李锐",
    "人性的枷锁": "毛姆",
    "1Q84": "村上春树",
    "韦伯古犹太教": "马克斯·韦伯",
    "自由及其背叛": "以赛亚·伯林",
    "穿越百年中东": "郭建龙",
    "汴京之围": "郭建龙",
    "巨婴国": "武志红",
    "宗教的本质": "费尔巴哈",
    "翦商：殷周之变与华夏新生": "李硕",
    "孔子大历史：初民、贵族与寡头们的早期华夏": "李硕",
    "祥瑞：王莽和他的时代": "张向荣",
    "浩罕国与西域政治": "潘志平",
    "金帐汗国兴衰史": "格列科夫、雅库博夫斯基",
    "岛上书店": "加布瑞埃拉·泽文",
    "西印度毁灭述略": "拉斯·卡萨斯",
    "我的奋斗-罗永浩": "罗永浩",
    "我身上有个不可战胜的夏天": "阿尔贝·加缪",
    "细说民国创立": "黎东方",
    "你当像鸟飞往你的山": "塔拉·韦斯特弗",
    "论道德的谱系": "尼采",
    "悲剧的诞生": "尼采",
    "查拉图斯特拉如是说": "尼采",
    "当尼采哭泣": "欧文·亚隆",
    "增长的极限": "德内拉·梅多斯",
    "存在与时间": "马丁·海德格尔",
    "拉丁美洲被切开的血管": "爱德华多·加莱亚诺",
    "我们时代的神经症人格": "卡伦·霍妮",
    "工作、消费主义和新穷人": "齐格蒙特·鲍曼",
    "几乎消失的偷闲艺术": "达尼·拉费里埃",
    "悲惨世界": "维克多·雨果",
    "大断裂": "弗朗西斯·福山",
    "信任": "弗朗西斯·福山",
    "海洋与文明": "林肯·佩恩",
    "我是谁或什么": "道格拉斯·侯世达",
    "两个世界的战争": "安东尼·帕戈登",
    "欧洲文明史": "弗朗索瓦·基佐",
    "亲密关系的转变": "安东尼·吉登斯",
    "爱欲之死": "韩炳哲",
    "亚洲史概说": "宫崎市定",
    "额尔古纳河右岸": "迟子建",
    "仲夏夜之梦": "威廉·莎士比亚",
    "存在主义是一种人道主义": "让-保罗·萨特",
    "给青年文人的忠告": "波德莱尔",
    "定西孤儿院纪事": "杨显惠",
    "古代人的日常生活": "王磊",
    "动物化的后现代": "东浩纪",
    "中县干部": "冯军旗",
    "上帝掷骰子吗量子物理史话": "曹天元",
    "局外人": "阿尔贝·加缪",
    "尤利西斯": "詹姆斯·乔伊斯",
    "乱伦禁忌及其起源": "爱弥尔·涂尔干",
    "白崇禧先生访问记录（上册）": "郭廷以",
    "神风特攻队": "大贯惠美子",
    "缅甸岁月": "乔治·奥威尔",
    "反抗者": "阿尔贝·加缪",
    "硅谷钢铁侠": "阿什利·万斯",
}


def text(fragment):
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(fragment)).strip()


def clean_author(raw):
    raw = re.sub(r"[\[［〔【(（][^\]］〕】)）]*[\]］〕】)）]", "", raw)
    raw = re.split(r"解读[：:主撰]|日期[：:]|出版机构|译丛编号|学术体系|研究领域|[|｜，]", raw)[0]
    raw = re.sub(r"^\s*(?:原著著者|著作著者|原作著者|著者)?[\s　:：]*", "", raw)
    raw = re.sub(r"^\s*作者[\s　:：]*", "", raw)
    raw = re.sub(r"\s*(编著|主编|著|撰|编|作|述)(?=\s|$|、|，|；).*$", "", raw.strip())
    raw = re.sub(r"\s*·\s*", "·", raw)
    raw = re.sub(r"·\d{4}.*$|·\S+\s*译$|^托名\s*", "", raw)
    raw = raw.strip(" 　·，、；")
    raw = re.sub(r"\s+\S{2,4}\s*译.*$", "", raw)
    raw = re.sub(r"\s*(?:原|口)$", "", raw)
    bad = r"署名|未附|查不到|不详|电子|青山|佚名|初稿|九层|作序|系列|随笔|小书|文献汇|性学报告|×"
    if len(raw) < 2 or len(raw) > 40 or re.search(bad, raw):
        return ""
    return raw


def author_of(meta):
    m = re.search(r"<strong>\s*(?:原著作者|作品著者|原著者|著者|原著|作者|撰者|口述)\s*</strong>(.*?)(?:</p>|</div>|$)", meta, re.S)
    if m:
        return clean_author(text(m.group(1)))
    plain = text(re.sub(r"<br\s*/?>", " | ", meta))
    plain = re.sub(r"^著者\s+([^、]+).*$", r"\1", plain)
    if re.search(r"\s(?:编著|主编|著|撰|编)(?:\s|$)|）著\s", plain):
        return clean_author(plain)
    # 没有「著」字时，第一段是作者；西文名中间的点不带空格
    return clean_author(re.split(r"\s+·\s+", plain)[0])


def main():
    entries = json.loads((ROOT / "readings.json").read_text(encoding="utf-8"))["entries"]
    out = {}
    for e in entries:
        path = ROOT / unquote(e.get("html") or "")
        if not path.is_file():
            continue
        src = path.read_text(encoding="utf-8", errors="ignore")
        body = src[src.find("<body"):]
        meta = re.search(r'class="(?:cover-meta|book-meta)"[^>]*>(.*?)</div>', body, re.S)
        sub = re.search(r'class="(?:cover-sub|cover-subtitle|book-subtitle)"[^>]*>(.*?)</(?:p|div)>', body, re.S)
        toc = re.findall(r'class="(?:toc-name|toc-desc)"[^>]*>(.*?)</span>', body, re.S)
        author = AUTHOR_FIX.get(e["title"]) or (author_of(meta.group(1)) if meta else "")
        item = {"s": text(sub.group(1))[:90] if sub else ""}
        if author:
            item["a"] = author
        if toc:
            item["t"] = re.sub(r"(?:第\s*[一二三四五六七八九十\d]+\s*[部分层]+|Layer\s*\d+)\s*[·:：]?\s*", "", " ".join(text(x) for x in toc))[:260]
        out[e["title"]] = item
    (ROOT / "search.json").write_text(
        json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(out)} 本写入 search.json，其中 {sum('a' in v for v in out.values())} 本有作者")


if __name__ == "__main__":
    main()

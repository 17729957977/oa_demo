"""通讯录：标准部门与模拟人员（与种子用户 name + department_name 一致）。"""

# 顺序即种子中非管理员用户的 id 递增顺序（demo 管理员后为第一条）。
CANONICAL_DEPARTMENTS: list[str] = [
    "总经办",
    "行政办公室",
    "投资部",
    "智能数据部",
    "技术策划部",
    "软件开发部",
    "智能应用部",
    "系统研发部",
]

MEMBERS_BY_DEPARTMENT: dict[str, list[str]] = {
    "总经办": ["王明", "李婷", "陈浩", "刘洋", "赵欣", "周磊"],
    "行政办公室": ["庞友华", "梁翠丽", "吴芳", "郑强", "孙丽", "何敏", "冯涛"],
    "投资部": ["杨宝圣", "钱进", "蒋薇", "韩雪", "邓超", "许可"],
    "智能数据部": ["罗斌", "沈悦", "丁远", "曹颖", "彭飞", "曾倩", "董磊"],
    "技术策划部": ["章魏康", "黄伟", "林娜", "袁杰", "戴琳", "姚军"],
    "软件开发部": ["程宇", "方敏", "任辉", "石蕾", "侯刚", "夏洁", "龚涛"],
    "智能应用部": ["谢佳钊", "张三", "欧洋", "卢静", "薛峰", "钱坤"],
    "系统研发部": ["蒋程", "傅敏", "魏强", "谭丽", "阎磊", "叶欣", "余波"],
}


def flat_address_book_entries() -> list[tuple[str, str]]:
    """(部门, 姓名) 扁平列表，顺序与种子用户 id（demo 之后）一致。"""
    out: list[tuple[str, str]] = []
    for dept in CANONICAL_DEPARTMENTS:
        for name in MEMBERS_BY_DEPARTMENT.get(dept, []):
            out.append((dept, name))
    return out

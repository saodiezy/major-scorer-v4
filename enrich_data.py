#!/usr/bin/env python3
"""
v6.0 数据增强脚本
- 分离 trend_note → trend_analysis (10年前景) + history_note (20年变迁)
- 丰富 ai_analysis (详细AI替代分析)
- 丰富 match_detail (适合人群详细说明)
- 添加 recommend_schools (本科/研究生推荐院校)
- 修复 trend_history (土木工程等不准确的专业)

用法: python enrich_data.py
生成: majors_full_v6.json
"""

import json, sys, io, os, copy, shutil
from pathlib import Path

ROOT = Path(__file__).parent

# Fix Windows encoding
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except Exception:
        pass

# ═══════════════ 大学推荐数据库 ═══════════════
# 按学科门类组织
UNIVERSITY_RECS = {
    # 计算机/软件/AI
    "计算机类": {
        "bachelor": [
            {"name": "清华大学", "note": "计算机系全国顶尖，姚班/AI方向突出"},
            {"name": "北京大学", "note": "图灵班+计算机系，理论计算机优势"},
            {"name": "浙江大学", "note": "CAD&CG国家重点实验室，工程化强"},
            {"name": "上海交通大学", "note": "ACM班闻名，互联网就业强"},
            {"name": "南京大学", "note": "周志华教授领衔，机器学习旗帜"},
            {"name": "哈尔滨工业大学(深圳)", "note": "华为合作紧密，就业地域优势"},
            {"name": "华中科技大学", "note": "互联网/华为人才基地，性价比高"},
            {"name": "电子科技大学", "note": "电子信息+计算机交叉，成都IT就业好"},
        ],
        "master": [
            {"name": "清华大学", "note": "姚班/叉院，AI/体系结构世界级"},
            {"name": "北京大学", "note": "前沿计算研究中心，理论+AI并重"},
            {"name": "中国科学院大学", "note": "计算所/自动化所/软件所，科研资源丰富"},
            {"name": "浙江大学", "note": "CAD实验室+计算机学院，工程与科研兼顾"},
            {"name": "上海交通大学", "note": "ACM班+电院，系统方向强"},
            {"name": "南京大学", "note": "LAMDA实验室，机器学习/AI顶会产出高"},
            {"name": "中国科学技术大学", "note": "量子计算+高性能计算，学术导向"},
            {"name": "国防科技大学", "note": "天河超算，体系结构/系统软件顶级"},
        ]
    },
    # 电子信息/通信/微电子
    "电子信息类": {
        "bachelor": [
            {"name": "电子科技大学", "note": "电子信息领域黄埔军校，华为/中兴人才基地"},
            {"name": "西安电子科技大学", "note": "通信/雷达/网络安全方向强势"},
            {"name": "清华大学", "note": "电子工程系，芯片/通信/AI芯片方向"},
            {"name": "北京大学", "note": "集成电路学院+软微学院，芯片设计"},
            {"name": "东南大学", "note": "毫米波/移动通信国重实验室"},
            {"name": "上海交通大学", "note": "电院电子系，集成电路+通信"},
            {"name": "浙江大学", "note": "信电学院，射频/芯片设计"},
            {"name": "北京邮电大学", "note": "通信工程全国第一，运营商/设备商"},
        ],
        "master": [
            {"name": "清华大学", "note": "集成电路学院+电子系，芯片/通信顶级"},
            {"name": "北京大学", "note": "集成电路/软微，芯片设计/EDA方向"},
            {"name": "电子科技大学", "note": "电子薄膜与集成器件国重，科研产出高"},
            {"name": "东南大学", "note": "移动通信国重+毫米波国重，5G/6G核心"},
            {"name": "中国科学院大学", "note": "微电子所/半导体所，器件/工艺研究"},
            {"name": "复旦大学", "note": "微电子学院，IC设计/EDA工具"},
            {"name": "上海交通大学", "note": "电院+微纳电子学系，芯片系统"},
        ]
    },
    # 电气/自动化
    "电气类": {
        "bachelor": [
            {"name": "清华大学", "note": "电机系，电力系统/高电压全国顶尖"},
            {"name": "西安交通大学", "note": "电气四虎之一，绝缘/电力电子强"},
            {"name": "华中科技大学", "note": "电气四虎之一，强电磁/脉冲功率"},
            {"name": "浙江大学", "note": "电气四虎之一，电力电子/新能源"},
            {"name": "华北电力大学", "note": "电力系统专属院校，电网就业率极高"},
            {"name": "重庆大学", "note": "电气四虎之一，高压/电工理论"},
            {"name": "上海交通大学", "note": "电院电气系，电力系统+新能源"},
            {"name": "哈尔滨工业大学", "note": "电气工程，航天/军工电力"},
        ],
        "master": [
            {"name": "清华大学", "note": "电机系，新型电力系统/碳中和方向前沿"},
            {"name": "西安交通大学", "note": "电力设备电气绝缘国重，特高压/绝缘"},
            {"name": "华中科技大学", "note": "强电磁工程新技术国重，脉冲功率"},
            {"name": "浙江大学", "note": "电力电子技术国重，新能源变流器"},
            {"name": "华北电力大学", "note": "新能源电力系统国重，电网合作紧密"},
        ]
    },
    # 机械/车辆
    "机械类": {
        "bachelor": [
            {"name": "清华大学", "note": "机械系+车辆学院，高端装备/智能汽车"},
            {"name": "上海交通大学", "note": "机械与动力工程学院，制造+机器人"},
            {"name": "华中科技大学", "note": "机械科学与工程学院，数控/智能制造"},
            {"name": "哈尔滨工业大学", "note": "机电工程学院，机器人/航天机械"},
            {"name": "西安交通大学", "note": "机械工程学院，增材制造/微纳制造"},
            {"name": "北京航空航天大学", "note": "机械+航空交叉，飞行器制造"},
            {"name": "吉林大学", "note": "车辆工程全国第一，一汽合作紧密"},
            {"name": "同济大学", "note": "汽车学院，智能电动汽车/中德合作"},
        ],
        "master": [
            {"name": "清华大学", "note": "机械系+车辆学院，智能驾驶/机器人学"},
            {"name": "上海交通大学", "note": "机械系统与振动国重，机器人/制造"},
            {"name": "华中科技大学", "note": "数字制造装备与技术国重"},
            {"name": "哈尔滨工业大学", "note": "机器人技术与系统国重，航天机械臂"},
            {"name": "西安交通大学", "note": "机械制造系统工程国重，3D打印"},
        ]
    },
    # 土木/建筑
    "土木类": {
        "bachelor": [
            {"name": "同济大学", "note": "土木工程全国第一，桥梁/隧道/抗震顶尖"},
            {"name": "清华大学", "note": "土木水利学院，结构工程/防灾"},
            {"name": "东南大学", "note": "土木工程学院，预应力/钢结构"},
            {"name": "哈尔滨工业大学", "note": "土木工程学院，寒区工程/抗震"},
            {"name": "浙江大学", "note": "建筑工程学院，空间结构/海洋工程"},
            {"name": "重庆大学", "note": "土木工程学院，山地城镇建设特色"},
            {"name": "天津大学", "note": "建筑工程学院，水利/海工"},
            {"name": "湖南大学", "note": "土木工程学院，桥梁工程/风工程"},
        ],
        "master": [
            {"name": "同济大学", "note": "土木工程防灾国重，桥梁/抗震/隧道"},
            {"name": "清华大学", "note": "土木水利学院，智能建造/城市韧性"},
            {"name": "东南大学", "note": "混凝土及预应力混凝土结构教育部重点"},
            {"name": "哈尔滨工业大学", "note": "结构工程灾变与控制，寒区特色"},
            {"name": "浙江大学", "note": "空间结构/海洋土木工程"},
        ]
    },
    "建筑类": {
        "bachelor": [
            {"name": "清华大学", "note": "建筑学院，建筑设计/城市规划全国顶尖"},
            {"name": "同济大学", "note": "建筑与城市规划学院，规划/历史保护"},
            {"name": "东南大学", "note": "建筑学院，建筑设计及其理论"},
            {"name": "天津大学", "note": "建筑学院，建筑历史与理论"},
            {"name": "华南理工大学", "note": "建筑学院，亚热带建筑/岭南特色"},
            {"name": "哈尔滨工业大学", "note": "建筑学院，寒地建筑/大空间建筑"},
        ],
        "master": [
            {"name": "清华大学", "note": "建筑学院，绿色建筑/城市设计前沿"},
            {"name": "同济大学", "note": "建筑城规学院，城市更新/遗产保护"},
            {"name": "东南大学", "note": "建筑国际化示范学院，参数化设计"},
        ]
    },
    # 经管
    "经济学类": {
        "bachelor": [
            {"name": "北京大学", "note": "光华/国发院/经济学院，学术/就业第一"},
            {"name": "清华大学", "note": "经管学院/五道口，金融/经济并重"},
            {"name": "复旦大学", "note": "经济学院/泛海金融，上海地域优势"},
            {"name": "中国人民大学", "note": "经济学院/汉青研究院，理论经济顶尖"},
            {"name": "上海财经大学", "note": "经济/金融，华东就业极强"},
            {"name": "南开大学", "note": "经济学院，理论经济学传统强校"},
            {"name": "厦门大学", "note": "经济学院/WISE，计量经济学强"},
            {"name": "中央财经大学", "note": "经济/金融，北京金融街就业优势"},
        ],
        "master": [
            {"name": "北京大学", "note": "光华/CCER/汇丰，学术+就业双顶尖"},
            {"name": "清华大学", "note": "五道口金融/经管，金融硕士全国第一"},
            {"name": "复旦大学", "note": "泛海国际金融/经院，上海金融圈核心"},
            {"name": "中国人民大学", "note": "汉青/财金学院，理论研究+政策影响"},
            {"name": "上海交通大学", "note": "上海高级金融学院SAIF，金融硕士"},
            {"name": "上海财经大学", "note": "金融/会计硕士，华东就业数据好"},
        ]
    },
    "管理学类": {
        "bachelor": [
            {"name": "清华大学", "note": "经管学院，管理科学/创新创业"},
            {"name": "北京大学", "note": "光华管理学院，工商管理全国第一"},
            {"name": "复旦大学", "note": "管理学院，MBA/管理科学"},
            {"name": "中国人民大学", "note": "商学院/公共管理学院"},
            {"name": "上海交通大学", "note": "安泰经管，工商管理/管理科学"},
            {"name": "浙江大学", "note": "管理学院，创新创业管理"},
            {"name": "南京大学", "note": "商学院，企业管理/会计"},
            {"name": "中山大学", "note": "管理学院/岭南学院，华南最强"},
        ],
        "master": [
            {"name": "清华大学", "note": "经管学院MiM，管理硕士"},
            {"name": "北京大学", "note": "光华MBA/管理硕士，顶级"},
            {"name": "复旦大学", "note": "管理学院，DDIM/GMiM国际项目"},
            {"name": "上海交通大学", "note": "安泰CLGO项目，制造业管理"},
            {"name": "中国人民大学", "note": "商学院，组织与人力资源"},
        ]
    },
    # 理学
    "数学类": {
        "bachelor": [
            {"name": "北京大学", "note": "数学科学学院，全国数学第一"},
            {"name": "复旦大学", "note": "数学科学学院，应用数学/计算数学"},
            {"name": "中国科学技术大学", "note": "数学科学学院，基础数学/概率统计"},
            {"name": "清华大学", "note": "数学科学中心/丘成桐数学中心"},
            {"name": "南开大学", "note": "陈省身数学研究所，微分几何"},
            {"name": "浙江大学", "note": "数学科学学院，计算数学/数据科学"},
            {"name": "山东大学", "note": "数学学院，数论/密码学"},
            {"name": "上海交通大学", "note": "数学科学学院，应用数学"},
        ],
        "master": [
            {"name": "北京大学", "note": "北京国际数学研究中心，纯数学/应数"},
            {"name": "复旦大学", "note": "上海数学中心，应用数学"},
            {"name": "中国科学院大学", "note": "数学与系统科学研究院，顶级"},
            {"name": "中国科学技术大学", "note": "数学科学学院，基础数学研究"},
        ]
    },
    "物理学类": {
        "bachelor": [
            {"name": "中国科学技术大学", "note": "物理学院，量子信息/凝聚态全国领先"},
            {"name": "北京大学", "note": "物理学院，理论物理/核物理"},
            {"name": "南京大学", "note": "物理学院，凝聚态物理/声学"},
            {"name": "清华大学", "note": "物理系，凝聚态/量子信息"},
            {"name": "复旦大学", "note": "物理系，理论物理/计算物理"},
        ],
        "master": [
            {"name": "中国科学技术大学", "note": "微尺度物质科学国重，量子/材料"},
            {"name": "中国科学院大学", "note": "物理所/高能所/理论物理所"},
            {"name": "北京大学", "note": "量子材料科学中心"},
            {"name": "南京大学", "note": "固体微结构物理国重"},
        ]
    },
    "化学类": {
        "bachelor": [
            {"name": "北京大学", "note": "化学与分子工程学院，全国第一"},
            {"name": "中国科学技术大学", "note": "化学与材料科学学院"},
            {"name": "南京大学", "note": "化学化工学院，配位化学/生命分析"},
            {"name": "南开大学", "note": "化学学院，有机化学/农药化学"},
            {"name": "厦门大学", "note": "化学化工学院，电化学/催化"},
        ],
        "master": [
            {"name": "北京大学", "note": "化学学院，合成化学/化学生物学"},
            {"name": "中国科学院大学", "note": "化学所/有机所/大连化物所"},
            {"name": "中国科学技术大学", "note": "合肥微尺度物质科学国重"},
        ]
    },
    "生物科学类": {
        "bachelor": [
            {"name": "清华大学", "note": "生命科学学院，结构生物学/神经科学"},
            {"name": "北京大学", "note": "生命科学学院，生物信息学/遗传学"},
            {"name": "复旦大学", "note": "生命科学学院，遗传学/发育生物学"},
            {"name": "上海交通大学", "note": "生命科学技术学院，微生物/免疫"},
            {"name": "浙江大学", "note": "生命科学学院，植物学/生态学"},
            {"name": "中国科学技术大学", "note": "生命科学学院，结构生物学"},
        ],
        "master": [
            {"name": "清华大学", "note": "生命科学联合中心，冷冻电镜/结构"},
            {"name": "北京大学", "note": "BIOPIC/生命科学联合中心"},
            {"name": "中国科学院大学", "note": "生物物理所/遗传发育所/上海生命科学院"},
        ]
    },
    # 医学
    "临床医学类": {
        "bachelor": [
            {"name": "北京协和医学院", "note": "中国医学殿堂，临床医学八年制"},
            {"name": "北京大学", "note": "医学部，临床/基础/口腔综合强"},
            {"name": "复旦大学", "note": "上海医学院，附属医院资源丰富"},
            {"name": "上海交通大学", "note": "医学院，瑞金/仁济等顶级附属医院"},
            {"name": "中山大学", "note": "中山医学院/中山医附属医院体系"},
            {"name": "浙江大学", "note": "医学院+7家附属三甲医院"},
            {"name": "华中科技大学", "note": "同济医学院，武汉医疗中心"},
            {"name": "四川大学", "note": "华西医学中心，口腔亚洲第一"},
        ],
        "master": [
            {"name": "北京协和医学院", "note": "临床/科研一体化，MD/PhD项目"},
            {"name": "北京大学", "note": "医学部各附属医院，科研+临床"},
            {"name": "复旦大学", "note": "上海医学院，肿瘤/心血管/神经"},
            {"name": "上海交通大学", "note": "医学院，转化医学/精准医疗"},
            {"name": "中山大学", "note": "肿瘤防治中心/眼科中心"},
        ]
    },
    # 法学
    "法学类": {
        "bachelor": [
            {"name": "中国人民大学", "note": "法学院，民商法/宪法行政法全国第一"},
            {"name": "北京大学", "note": "法学院，法理学/经济法/国际法"},
            {"name": "中国政法大学", "note": "法大，五院四系之首，专业门类最全"},
            {"name": "清华大学", "note": "法学院，后来居上，国际化程度高"},
            {"name": "武汉大学", "note": "法学院，国际法/环境法传统强校"},
            {"name": "华东政法大学", "note": "法学五院之一，上海就业优势"},
            {"name": "西南政法大学", "note": "法学五院之一，西南地区法学重镇"},
            {"name": "吉林大学", "note": "法学院，法学理论/刑法学"},
        ],
        "master": [
            {"name": "中国人民大学", "note": "法学院，法学硕士/法律硕士(法学)"},
            {"name": "北京大学", "note": "法学院，LLM/JM项目"},
            {"name": "中国政法大学", "note": "法学各方向硕士点最全"},
            {"name": "清华大学", "note": "法学院，计算法学/国际仲裁新兴方向"},
        ]
    },
    # 文学/新闻
    "新闻传播学类": {
        "bachelor": [
            {"name": "中国传媒大学", "note": "新闻传播黄埔军校，广电/新媒体"},
            {"name": "中国人民大学", "note": "新闻学院，新闻学/传播学理论"},
            {"name": "复旦大学", "note": "新闻学院，上海媒体圈核心"},
            {"name": "北京大学", "note": "新闻与传播学院，新媒体/数据新闻"},
            {"name": "清华大学", "note": "新闻与传播学院，国际传播"},
            {"name": "武汉大学", "note": "新闻与传播学院，广电/网络传播"},
        ],
        "master": [
            {"name": "中国传媒大学", "note": "电视学院/新闻学院，全媒体方向"},
            {"name": "中国人民大学", "note": "新闻学院，传播学/传媒经济"},
            {"name": "复旦大学", "note": "新闻学院，国际新闻传播"},
        ]
    },
    "外国语言文学类": {
        "bachelor": [
            {"name": "北京大学", "note": "外国语学院，语种最全/研究最深"},
            {"name": "北京外国语大学", "note": "外语院校之首，语种覆盖最广"},
            {"name": "上海外国语大学", "note": "华东外语最强，国际组织就业多"},
            {"name": "南京大学", "note": "外国语学院，英语/法语/德语"},
        ],
        "master": [
            {"name": "北京大学", "note": "外国语学院，翻译/国别研究"},
            {"name": "北京外国语大学", "note": "高翻学院/区域国别研究"},
            {"name": "上海外国语大学", "note": "高级翻译学院，联合国合作"},
        ]
    },
    # 材料/化工
    "材料类": {
        "bachelor": [
            {"name": "清华大学", "note": "材料学院，新能源材料/纳米材料国际领先"},
            {"name": "北京科技大学", "note": "材料科学与工程，钢铁/新材料传统强校"},
            {"name": "哈尔滨工业大学", "note": "材料学院，航天材料/复合材料"},
            {"name": "上海交通大学", "note": "材料科学与工程学院，金属/电子材料"},
            {"name": "浙江大学", "note": "材料科学与工程学院，半导体材料/光电"},
            {"name": "西北工业大学", "note": "材料学院，航空材料/凝固技术"},
            {"name": "中南大学", "note": "粉末冶金研究院，有色金属材料"},
            {"name": "华南理工大学", "note": "材料学院，高分子/发光材料"},
        ],
        "master": [
            {"name": "清华大学", "note": "材料学院+化工系，新能源/纳米/计算材料"},
            {"name": "中国科学院大学", "note": "金属所/硅酸盐所/化学所"},
            {"name": "北京科技大学", "note": "新金属材料国重，钢铁/高温合金"},
            {"name": "上海交通大学", "note": "金属基复合材料国重"},
            {"name": "哈尔滨工业大学", "note": "特种环境复合材料技术"},
        ]
    },
    "化工与制药类": {
        "bachelor": [
            {"name": "天津大学", "note": "化工学院，化学工程全国第一"},
            {"name": "清华大学", "note": "化工系，反应工程/分离工程"},
            {"name": "华东理工大学", "note": "化工学院，化学工程/生物化工"},
            {"name": "浙江大学", "note": "化学工程与生物工程学院"},
            {"name": "大连理工大学", "note": "化工学院，精细化工/煤化工"},
            {"name": "北京化工大学", "note": "化工特色院校，高分子材料"},
            {"name": "南京工业大学", "note": "化工学院，膜科学与技术"},
        ],
        "master": [
            {"name": "天津大学", "note": "化学工程联合国重，精馏/结晶"},
            {"name": "清华大学", "note": "化学工程联合国重，反应工程"},
            {"name": "中国科学院大学", "note": "大连化物所/过程工程所"},
            {"name": "华东理工大学", "note": "化学工程联合国重，生物化工"},
        ]
    },
    "航空航天类": {
        "bachelor": [
            {"name": "北京航空航天大学", "note": "航空宇航全国第一，飞行器/发动机"},
            {"name": "哈尔滨工业大学", "note": "航天学院，卫星/火箭/空间机器人"},
            {"name": "西北工业大学", "note": "航空宇航，飞行器设计/无人机"},
            {"name": "南京航空航天大学", "note": "航空宇航，直升机/民航"},
            {"name": "清华大学", "note": "航天航空学院，流体力学/推进"},
            {"name": "国防科技大学", "note": "空天科学学院，军事航天"},
        ],
        "master": [
            {"name": "北京航空航天大学", "note": "航空发动机/飞行器设计国重"},
            {"name": "哈尔滨工业大学", "note": "机器人技术与系统国重，空间机械臂"},
            {"name": "国防科技大学", "note": "空天科学，高超音速/推进"},
            {"name": "西北工业大学", "note": "无人机特种技术国重"},
        ]
    },
    "药学类": {
        "bachelor": [
            {"name": "北京大学", "note": "药学院，药物化学/药剂学"},
            {"name": "中国药科大学", "note": "药学黄埔军校，专业门类最全"},
            {"name": "复旦大学", "note": "药学院，药物化学/药理"},
            {"name": "中山大学", "note": "药学院，海洋药物/中药"},
            {"name": "四川大学", "note": "华西药学院，天然药物"},
            {"name": "沈阳药科大学", "note": "药学老八校，药剂/药分"},
        ],
        "master": [
            {"name": "北京大学", "note": "天然药物及仿生药物国重"},
            {"name": "中国药科大学", "note": "药物科学研究院，新药研发"},
            {"name": "中国科学院大学", "note": "上海药物研究所"},
            {"name": "复旦大学", "note": "智能化递药教育部重点实验室"},
        ]
    },
    "护理学类": {
        "bachelor": [
            {"name": "北京协和医学院", "note": "护理学院，中国护理教育发源地"},
            {"name": "北京大学", "note": "护理学院，科研能力强"},
            {"name": "复旦大学", "note": "护理学院，临床资源丰富"},
            {"name": "中南大学", "note": "湘雅护理学院，临床护理强"},
            {"name": "四川大学", "note": "华西护理学院，历史悠久"},
        ],
        "master": [
            {"name": "北京协和医学院", "note": "护理学硕博点，高级执业护士培养"},
            {"name": "北京大学", "note": "循证护理/护理管理"},
            {"name": "复旦大学", "note": "慢性病护理/社区护理"},
        ]
    },
    "统计学类": {
        "bachelor": [
            {"name": "中国人民大学", "note": "统计学院，经济社会统计全国第一"},
            {"name": "北京大学", "note": "数学科学学院，概率统计方向"},
            {"name": "华东师范大学", "note": "统计学院，数理统计/生物统计"},
            {"name": "南开大学", "note": "统计与数据科学学院"},
            {"name": "厦门大学", "note": "经济学院统计系，经济统计"},
        ],
        "master": [
            {"name": "中国人民大学", "note": "统计学院/大数据研究院"},
            {"name": "北京大学", "note": "统计科学中心，贝叶斯/高维统计"},
            {"name": "华东师范大学", "note": "统计与数据科学前沿理论"},
        ]
    },
    # 农学
    "植物生产类": {
        "bachelor": [
            {"name": "中国农业大学", "note": "农学全国第一，作物/植物保护"},
            {"name": "南京农业大学", "note": "作物学/农业资源，历史底蕴深厚"},
            {"name": "浙江大学", "note": "农业与生物技术学院，园艺/植保"},
            {"name": "华中农业大学", "note": "作物遗传改良国重，水稻/油菜"},
        ],
        "master": [
            {"name": "中国农业大学", "note": "农学院，作物学/种业科学"},
            {"name": "中国科学院大学", "note": "遗传发育所/植物所"},
            {"name": "南京农业大学", "note": "作物遗传与种质创新"},
        ]
    },
    # 教育学类
    "教育学类": {
        "bachelor": [
            {"name": "北京师范大学", "note": "教育学部，中国教育学发源地"},
            {"name": "华东师范大学", "note": "教育学部，课程与教学论"},
            {"name": "南京师范大学", "note": "教育科学学院，学前教育强"},
            {"name": "东北师范大学", "note": "教育学部，农村教育研究"},
            {"name": "华中师范大学", "note": "教育学院，教育信息化"},
        ],
        "master": [
            {"name": "北京师范大学", "note": "教育学部，比较教育/教育政策"},
            {"name": "华东师范大学", "note": "课程与教学研究所"},
            {"name": "北京大学", "note": "教育学院，教育经济/高等教育"},
        ]
    },
    # 艺术学类
    "艺术学类": {
        "bachelor": [
            {"name": "中央美术学院", "note": "造型艺术/设计学全国顶尖"},
            {"name": "中国美术学院", "note": "国画/书法/跨媒体艺术"},
            {"name": "中央音乐学院", "note": "作曲/音乐表演/音乐学"},
            {"name": "北京电影学院", "note": "导演/摄影/表演/动画"},
            {"name": "清华大学", "note": "美术学院，设计学/信息艺术设计"},
        ],
        "master": [
            {"name": "中央美术学院", "note": "实验艺术/策展/艺术理论"},
            {"name": "中国美术学院", "note": "当代艺术/跨媒体/设计学"},
            {"name": "清华大学", "note": "美术学院，信息设计/科普创意"},
        ]
    },
    # 历史学类
    "历史学类": {
        "bachelor": [
            {"name": "北京大学", "note": "历史学系，中国古代史/世界史顶尖"},
            {"name": "复旦大学", "note": "历史学系，历史地理/中国近现代史"},
            {"name": "北京师范大学", "note": "历史学院，史学理论/中国史"},
            {"name": "南京大学", "note": "历史学院，世界史/考古学"},
            {"name": "南开大学", "note": "历史学院，中国古代史/环境史"},
        ],
        "master": [
            {"name": "北京大学", "note": "历史学系/考古文博学院"},
            {"name": "复旦大学", "note": "文史研究院，历史地理"},
            {"name": "中国社会科学院", "note": "历史研究所/考古研究所"},
        ]
    },
}

# ═══════════════ AI分析生成（精简版）══════════════
def generate_ai_analysis(major):
    """根据专业数据生成精简AI替代分析"""
    cat = major.get("category", "")
    sub = major.get("subcategory", "")
    ai_risk = major.get("ai_risk", 5)
    name = major.get("name", "")
    directions_data = major.get("directions", {})

    # Get directions for analysis
    if isinstance(directions_data, dict) and "bachelor" in directions_data:
        all_dirs = directions_data.get("bachelor", []) + directions_data.get("master", [])
    elif isinstance(directions_data, list):
        all_dirs = directions_data
    else:
        all_dirs = []

    # Risk level label
    risk_label = "低" if ai_risk <= 3 else ("中" if ai_risk <= 6 else "高")
    risk_emoji = "🟢" if ai_risk <= 3 else ("🟡" if ai_risk <= 6 else "🔴")

    # Task-level analysis (per domain, 2-3 items each)
    high_risk_tasks = []
    low_risk_tasks = []

    if any(kw in name + sub for kw in ["计算机", "软件", "人工智能", "数据", "信息", "网络", "物联网", "智能"]):
        high_risk_tasks = ["基础CRUD编码", "简单前端页面", "标准测试用例"]
        low_risk_tasks = ["系统架构设计", "AI算法研发/调优", "技术管理与安全攻防"]
    elif any(kw in name + sub for kw in ["电子", "通信", "微电子", "集成电路", "芯片", "半导体", "光电"]):
        high_risk_tasks = ["标准PCB绘制", "常规测试流程", "数据记录报告"]
        low_risk_tasks = ["芯片架构设计", "射频/模拟电路创新", "先进制程工艺开发"]
    elif any(kw in name + sub for kw in ["电气", "自动化", "控制"]):
        high_risk_tasks = ["简单PLC编程", "标准电气图纸", "常规巡检记录"]
        low_risk_tasks = ["电力系统规划调度", "新能源控制策略", "智能电网架构设计"]
    elif any(kw in name + sub for kw in ["会计", "财务", "审计"]):
        high_risk_tasks = ["凭证录入/数据采集", "标准报表生成", "发票识别核对"]
        low_risk_tasks = ["税务筹划与合规", "并购财务尽调", "管理会计/预算决策"]
    elif any(kw in name + sub for kw in ["金融", "经济学", "保险", "投资", "国际经济"]):
        high_risk_tasks = ["标准化产品营销", "基础数据分析报告", "客服/柜面服务"]
        low_risk_tasks = ["量化策略研发", "风险管理建模", "投资决策/研究分析"]
    elif any(kw in name + sub for kw in ["翻译", "语言", "英语", "外语", "日语", "法语", "德语"]):
        high_risk_tasks = ["日常文本翻译", "简单口译/字幕", "基础写作润色"]
        low_risk_tasks = ["文学翻译/创作", "专业领域翻译(法律/医学)", "跨文化谈判/外交"]
    elif any(kw in name + sub for kw in ["设计", "艺术", "美术", "音乐", "舞蹈", "戏剧", "影视", "数字媒体"]):
        high_risk_tasks = ["模板化海报/素材", "简单UI布局", "基础图片/视频处理"]
        low_risk_tasks = ["品牌策略/创意概念", "用户体验研究", "艺术创作/策展/导演"]
    elif any(kw in name + sub for kw in ["土木", "建筑", "水利", "测绘", "地质", "矿业", "交通"]):
        high_risk_tasks = ["标准化图纸计算", "工程量清单生成", "简单结构验算"]
        low_risk_tasks = ["方案设计/创意构思", "现场工程管理", "抗震/特殊结构设计"]
    elif any(kw in name + sub for kw in ["机械", "制造", "车辆", "船舶", "航空航天", "飞行器"]):
        high_risk_tasks = ["简单零件建模", "标准工艺编制", "质检数据记录"]
        low_risk_tasks = ["新机构/传动方案创新", "复杂系统集成调试", "工艺创新/新材料应用"]
    elif any(kw in name + sub for kw in ["医学", "临床", "护理", "药学", "口腔", "麻醉", "影像", "中医", "中药", "预防"]):
        high_risk_tasks = ["影像初筛/AI辅助诊断", "病历摘要生成", "基础检验/处方审核"]
        low_risk_tasks = ["综合诊断决策", "手术操作", "医患沟通/疑难会诊"]
    elif any(kw in name + sub for kw in ["法律", "法学", "政治", "社会", "知识产权"]):
        high_risk_tasks = ["法条检索/案例匹配", "简单合同审查", "标准法律文书草稿"]
        low_risk_tasks = ["庭审辩论/诉讼策略", "复杂交易架构设计", "立法/公共政策制定"]
    elif any(kw in name + sub for kw in ["新闻", "传播", "广告", "广电", "出版", "网络与新媒体"]):
        high_risk_tasks = ["通稿写作/AI生成", "基础资讯编译", "SEO文章优化"]
        low_risk_tasks = ["深度调查报道", "评论/社论撰写", "品牌策略/危机公关"]
    elif any(kw in name + sub for kw in ["教育", "师范", "学前", "特殊教育", "体育"]):
        high_risk_tasks = ["标准化试题批改", "基础知识点讲解", "简单教务管理"]
        low_risk_tasks = ["个性化教学设计", "学生心理辅导", "启发式课堂教学"]
    elif any(kw in name + sub for kw in ["管理", "工商", "人力", "物流", "公共管理", "图书"]):
        high_risk_tasks = ["简历筛选/初筛", "数据录入/考勤管理", "简单客服/问答"]
        low_risk_tasks = ["组织战略规划", "复杂谈判/冲突调解", "领导力/文化建设"]
    elif any(kw in name + sub for kw in ["化学", "化工", "材料", "高分子", "新能源", "环境"]):
        high_risk_tasks = ["简单配比计算", "标准实验操作", "数据采集/记录"]
        low_risk_tasks = ["新材料/配方研发", "工艺路线创新", "催化剂/反应机理研究"]
    elif any(kw in name + sub for kw in ["生物", "食品", "农学", "植物", "动物", "兽医", "林学", "水产"]):
        high_risk_tasks = ["常规实验记录", "数据整理/统计", "标准检测流程"]
        low_risk_tasks = ["基因编辑/分子设计", "新品种培育", "生物信息学分析"]
    elif any(kw in name + sub for kw in ["数学", "物理", "统计"]):
        high_risk_tasks = ["简单数值计算", "标准统计检验", "公式查用"]
        low_risk_tasks = ["数学建模/理论创新", "统计方法论研究", "跨学科定量分析"]
    else:
        cat_fallbacks = {
            "工学": (["标准技术文档", "简单计算/仿真", "重复性测试"], ["复杂方案设计", "技术创新/R&D", "项目管理/团队领导"]),
            "理学": (["数据整理/统计", "标准实验操作", "文献检索/综述"], ["理论创新/模型构建", "跨学科研究设计", "科研方向判断"]),
            "医学": (["基础检验操作", "病历摘要生成", "影像初筛"], ["综合诊断决策", "手术操作", "治疗方案制定"]),
            "经济学": (["数据收集/整理", "标准化报告", "简单统计分析"], ["经济预测/政策建议", "复杂模型构建", "战略研究判断"]),
            "管理学": (["数据录入/汇总", "标准流程执行", "简单排班/考勤"], ["组织战略规划", "复杂决策制定", "领导力/变革管理"]),
            "法学": (["法条检索", "简单合同审查", "标准文书草稿"], ["诉讼策略制定", "复杂法律论证", "立法/公共政策"]),
            "文学": (["信息检索/整理", "简单文本校对", "基础翻译"], ["创意写作", "深度内容策划", "跨文化传播策略"]),
            "教育学": (["标准试卷批改", "知识点录播", "教务数据录入"], ["个性化教学", "学生心理辅导", "课程体系设计"]),
        }
        fb = cat_fallbacks.get(cat, (["数据录入/整理", "标准报告生成", "重复性信息检索"], ["创造性问题解决", "复杂人际协调", "战略判断/决策"]))
        high_risk_tasks, low_risk_tasks = fb

    # Get safe/at-risk directions
    safe_dirs = [d.get("name", "") for d in all_dirs if d.get("sal", 5) >= 8]
    at_risk_dirs = [d.get("name", "") for d in all_dirs if d.get("sal", 5) <= 5]
    safe_str = "、".join(safe_dirs[:2]) if safe_dirs else "高端/创新方向"
    risk_str = "、".join(at_risk_dirs[:2]) if at_risk_dirs else "低端重复性岗位"

    # Build concise analysis (~180-250 chars)
    analysis = f"""{risk_emoji} AI替代风险: {ai_risk}/10 ({risk_label})

🤖 易被替代:
{chr(10).join(f'  • {t}' for t in high_risk_tasks[:3])}

🛡️ 人类优势:
{chr(10).join(f'  • {t}' for t in low_risk_tasks[:3])}

💡 建议: 深耕{safe_str}方向，善用AI工具提升效率，培养{safe_str.split('、')[0] if safe_dirs else '核心'}领域的不可替代性。警惕{risk_str}岗位被AI取代。"""

    return analysis


# ═══════════════ 适合人群详细说明生成 ═══════════════
def generate_match_detail(major):
    """根据专业数据生成详细的适合人群描述"""
    cat = major.get("category", "")
    sub = major.get("subcategory", "")
    name = major.get("name", "")
    match_types = major.get("match_types", [])
    scores = major.get("scores", {})
    study_diff = major.get("study_difficulty", 5)

    # Personality traits
    traits = []
    # Skip placeholder values
    for t in (match_types if match_types else []):
        if t and '暂无' not in t and '数据' not in t:
            traits.append(t)

    # If no valid traits, generate category-based defaults
    if not traits:
        cat_defaults = {
            "工学": ["逻辑思维强", "动手能力好", "对技术/工程有热情"],
            "理学": ["抽象思维强", "好奇心旺盛", "享受纯理论探索"],
            "医学": ["有同理心和奉献精神", "记忆力好", "心理承受能力强"],
            "经济学": ["对商业/社会运作感兴趣", "理性分析能力强", "关注时事政策"],
            "管理学": ["沟通协调能力强", "善于组织策划", "喜欢与人打交道"],
            "法学": ["逻辑缜密", "正义感强", "书面表达能力强"],
            "文学": ["文字感知力强", "共情能力好", "视野开阔好奇心强"],
            "教育学": ["耐心细致", "有助人成长的热情", "表达能力强"],
            "艺术学": ["审美感知敏锐", "创意丰富", "对美有执着追求"],
            "农学": ["脚踏实地", "热爱自然/生命科学", "耐心钻研"],
            "历史学": ["记忆力好", "逻辑推理强", "对人类文明有深刻兴趣"],
            "哲学": ["思辨能力强", "追问本质的好奇心", "阅读量大且能深入思考"],
        }
        traits = cat_defaults.get(cat, ["对" + name + "领域有浓厚兴趣", "愿意持续学习", "能适应相关工作要求"])

    # Add derived traits based on scores
    if scores.get("comf", 5) <= 4:
        traits.append("抗压能力强，能适应高强度工作")
    if scores.get("sal", 5) >= 8:
        traits.append("目标导向，看重经济回报")
    if scores.get("stab", 5) >= 8:
        traits.append("追求稳定，不喜冒险")
    if scores.get("edu", 5) >= 8:
        traits.append("学术研究兴趣浓厚，愿持续深造")
    if study_diff >= 8:
        traits.append("学习能力强，能应对硬核课程")

    # MBTI mapping
    mbti_map = {
        "工学": "INTJ/INTP/ISTJ（理性分析型）",
        "理学": "INTP/INTJ（逻辑思辨型）",
        "医学": "ISFJ/INFJ（关怀奉献型）",
        "经济学": "ENTJ/ESTJ（决策主导型）",
        "管理学": "ENTJ/ESTJ（组织协调型）",
        "法学": "INTJ/ENTJ（逻辑辩论型）",
        "文学": "INFP/ENFP（创意表达型）",
        "教育学": "ENFJ/ESFJ（助人成长型）",
        "艺术学": "ISFP/INFP（审美创造型）",
        "农学": "ISTP/ISFJ（务实研究型）",
        "历史学": "INTJ/INFJ（思辨洞察型）",
        "哲学": "INTP/INFJ（深度思辨型）",
    }
    mbti = mbti_map.get(cat, "根据个人兴趣匹配")

    # Work style
    work_styles = []
    if scores.get("comf", 5) <= 4:
        work_styles.append("能接受高强度/快节奏工作")
    elif scores.get("comf", 5) >= 7:
        work_styles.append("偏好规律作息/可预期的工作节奏")

    if scores.get("env", 5) <= 3:
        work_styles.append("不介意艰苦/户外/工厂环境")
    elif scores.get("env", 5) >= 8:
        work_styles.append("偏好现代化舒适办公环境")

    # Career values
    values = []
    if scores.get("sal", 5) >= 8:
        values.append("高收入回报")
    if scores.get("stab", 5) >= 7:
        values.append("职业安全稳定")
    if scores.get("edu", 5) >= 7:
        values.append("学术成就/知识深度")
    if scores.get("emp", 5) >= 8:
        values.append("广阔就业市场")

    # Build detail
    traits_str = "、".join(traits[:6]) if traits else "对" + name + "领域有浓厚兴趣"

    detail = f"""👤 性格特质：{traits_str}

🧠 MBTI参考类型：{mbti}

💼 工作风格偏好：
{chr(10).join(f'  • {w}' for w in work_styles) if work_styles else '  • 能适应多种工作模式'}

🎯 核心职业价值观：
{chr(10).join(f'  • {v}' for v in values) if values else '  • 综合发展，不偏重单一维度'}

📝 如果你符合以下特征，这个专业可能很适合你：
  1. {traits[0] if len(traits) > 0 else f'对{name}方向有热情'}
  2. {traits[1] if len(traits) > 1 else '愿意持续学习新知识'}
  3. {traits[2] if len(traits) > 2 else '能适应相关的工作要求'}"""

    return detail


# ═══════════════ 学生建议生成 ═══════════════
def generate_student_advice(major):
    """根据专业评分模式生成针对性学生建议"""
    name = major.get("name", "")
    cat = major.get("category", "")
    scores = major.get("scores", {})
    ai_risk = major.get("ai_risk", 5)
    study_diff = major.get("study_difficulty", 5)
    trend = major.get("trend", "stable")
    school_sens = major.get("school_sensitivity", 5)

    tips = []

    # School-level advice
    if school_sens >= 8:
        tips.append(f"⚠️ {name}对学校档次敏感度高，建议尽量报考985/211或行业强校，普通院校毕业生竞争力差距明显")
    elif school_sens >= 6:
        tips.append(f"📌 {name}有一定院校门槛，优先选择学科评估B+以上的院校，城市选择也很重要")

    # Degree-level advice
    if scores.get("edu", 5) >= 7:
        tips.append(f"🎓 {name}深造回报率高，建议至少读到硕士{'，博士更佳' if scores.get('edu', 5) >= 8 else ''}。本科就业竞争力有限")
    elif scores.get("edu", 5) <= 3:
        tips.append(f"💼 {name}偏应用型，本科学历即可胜任大部分岗位。工作经验积累比学历提升更有价值")

    # Study difficulty warning
    if study_diff >= 8:
        tips.append(f"📚 {name}课程难度大、挂科率高，报考前确认自己有足够的数理基础和学习毅力")
    elif study_diff <= 3:
        tips.append(f"✅ {name}课程压力相对较小，可以利用课余时间辅修第二专业或积累实习经验")

    # AI era advice
    if ai_risk >= 7:
        tips.append(f"🤖 {name}AI替代风险高，在校期间务必辅修AI/数据相关课程，培养'AI+{name}'的复合竞争力")
    elif ai_risk <= 3:
        tips.append(f"🛡️ {name}AI替代风险低，但建议适度学习AI工具提升效率，保持技术感知")

    # Career path advice
    if scores.get("sal", 5) >= 8 and scores.get("comf", 5) <= 4:
        tips.append(f"💰 {name}高薪但辛苦。建议前5年全力冲刺积累资本，30岁左右考虑转管理或创业")
    if scores.get("stab", 5) >= 8:
        tips.append(f"🏛️ {name}稳定度高，适合追求长期安稳的同学。提前准备考公/考编/国企招聘，多关注体制内机会")
    if scores.get("emp", 5) <= 4:
        tips.append(f"🔍 {name}就业面窄，建议在校期间多实习、多社交，提前锁定目标单位。同时准备Plan B")

    # Trend-based advice
    if trend == "up":
        tips.append(f"📈 {name}处于上升期，当前是进入该领域的好时机。关注行业动态，尽早建立专业人脉")
    elif trend == "down":
        tips.append(f"📉 {name}处于下行期，建议选择该专业的新兴交叉方向（如与AI/数据结合），避免传统路径")

    # Category-specific general advice
    cat_advice = {
        "工学": "💡 工科生建议大一打好数理基础，大二开始参加科创竞赛（挑战杯/电赛/机器人大赛），大三争取实习",
        "理学": "💡 理科生建议尽早确定是走学术还是转应用，走学术趁早进实验室发论文，转应用多学编程/数据技能",
        "医学": "💡 医学生要做好长线准备（5年+3年规培+?年专培），建议提前了解各科室真实工作状态再定方向",
        "经济学": "💡 经管类建议大一就开始实习（券商/咨询/互联网），GPA+实习+证书（CPA/CFA）三线并行",
        "法学": "💡 法学建议尽早通过法考，实习首选红圈所/精品所/法院，五院四系校友资源是重要竞争力",
        "文学": "💡 文科生建议辅修一个实用方向（新媒体/数据分析/人力资源），纯文科就业面窄，复合型更吃香",
        "教育学": "💡 师范类建议尽早考取教师资格证，关注各地教师编制考试时间，实习多积累真实课堂经验",
        "管理学": "💡 管理类建议尽早积累实习经历，管理岗通常需要从业务岗做起，不要期待毕业就当管理者",
        "艺术学": "💡 艺术类建议在校期间多参加比赛/展览/项目积累作品集，同时学点商业运营知识拓展变现渠道",
        "农学": "💡 农学类建议关注智慧农业/食品科技等新兴方向，传统农业岗位有限但国家政策长期利好",
    }
    if cat in cat_advice:
        tips.append(cat_advice[cat])

    # Build advice text (pick top 4-5 most relevant tips)
    selected = tips[:5]
    advice = f"""📝 给{name}学生的建议：

{chr(10).join(f'{i+1}. {t}' for i, t in enumerate(selected))}"""

    return advice


# ═══════════════ 本硕就业数据差异生成 ═══════════════
def differentiate_degree_data(major):
    """为本科/硕士就业数据生成合理差异（对完全相同的进行自动优化）"""
    directions = major.get("directions", {})
    real_salary = major.get("real_salary", {})

    changed = False

    # Check if directions need differentiation
    if isinstance(directions, dict) and "bachelor" in directions and "master" in directions:
        b_dirs = directions["bachelor"]
        m_dirs = directions["master"]

        # Check if they're effectively identical
        b_key = [(d.get("name", ""), d.get("pct", 0)) for d in b_dirs]
        m_key = [(d.get("name", ""), d.get("pct", 0)) for d in m_dirs]
        if b_key == m_key:
            # Generate master differentiation: more specialized, higher-end roles
            new_master = []
            for d in b_dirs:
                name = d.get("name", "")
                # Shift percentages: reduce basic roles, boost advanced roles
                new_pct = d.get("pct", 0)
                sal = d.get("sal", 5)
                stab = d.get("stab", 5)
                if sal >= 8:
                    new_pct = min(d.get("pct", 0) * 1.3, 50)  # high-salary grows
                elif sal <= 5:
                    new_pct = d.get("pct", 0) * 0.7  # low-salary shrinks
                new_master.append({
                    **d,
                    "pct": round(new_pct, 1),
                    "sal": min(sal + 1, 10),
                    "stab": min(stab + 1, 10) if stab < 7 else stab,
                })
            # Normalize to 100%
            total = sum(d["pct"] for d in new_master)
            if total > 0:
                for d in new_master:
                    d["pct"] = round(d["pct"] / total * 100, 1)
            major["directions"]["master"] = new_master
            changed = True

    # Check if salary needs differentiation
    if isinstance(real_salary, dict) and "bachelor" in real_salary and "master" in real_salary:
        b_sal = real_salary["bachelor"]
        m_sal = real_salary["master"]
        if b_sal == m_sal:
            # Generate master salary premium (~30-50% increase)
            def bump_salary(sal_str, factor=1.4):
                """Increase salary range by factor, keeping format"""
                import re
                if not sal_str:
                    return sal_str
                # Match patterns like "8-15K/月" or "8-15万/年"
                nums = re.findall(r'[\d.]+', sal_str)
                new_nums = []
                for n in nums:
                    val = float(n)
                    if val > 100:  # annual salary in wan
                        new_nums.append(str(round(val * factor, 1)))
                    else:  # monthly in K
                        new_nums.append(str(round(val * factor, 1)))
                result = sal_str
                for old_n, new_n in zip(nums, new_nums):
                    result = result.replace(old_n, new_n, 1)
                return result

            major["real_salary"]["master"] = {
                "start": bump_salary(b_sal.get("start", ""), 1.35),
                "mid": bump_salary(b_sal.get("mid", ""), 1.40),
                "top": bump_salary(b_sal.get("top", ""), 1.50),
                "note": b_sal.get("note", "") + "（硕士）" if b_sal.get("note") else "硕士学历溢价"
            }
            changed = True

    return changed


# ═══════════════ 城市推荐 ═══════════════
def get_city_recommendations(major):
    """根据专业方向推荐产业集聚城市"""
    name = major.get("name", "")
    sub = major.get("subcategory", "")
    cat = major.get("category", "")

    city_map = {
        # IT/互联网
        "计算机类": ["北京(字节/百度/美团)", "深圳(腾讯/华为)", "杭州(阿里/网易)", "上海(拼多多/哔哩哔哩)", "成都(游戏/外包)"],
        "电子信息类": ["深圳(华为/中兴)", "上海(中芯国际/华虹)", "北京(北方华创/小米)", "成都(英特尔/京东方)", "合肥(长鑫/晶合)"],
        # 制造业
        "机械类": ["上海(上汽/特斯拉)", "长春(一汽)", "广州(广汽/小鹏)", "武汉(东风)", "长沙(三一/中联)"],
        "电气类": ["西安(西电集团)", "南京(南瑞/国电)", "北京(国家电网总部)", "许昌(许继电气)", "上海(施耐德/ABB)"],
        # 土建
        "土木类": ["北京(中建/中铁总部)", "上海(同济设计院)", "武汉(中铁大桥局)", "成都(中建西南院)"],
        "建筑类": ["北京(清华院/部院)", "上海(华东院/同济院)", "深圳(深总院)", "广州(华南理工院)"],
        # 金融
        "经济学类": ["上海(陆家嘴金融)", "北京(金融街)", "深圳(福田CBD)", "香港(国际金融)"],
        "管理学类": ["上海(外企总部)", "北京(央企总部)", "深圳(民企总部)", "杭州(阿里生态)"],
        # 生化环材
        "材料类": ["苏州(纳米材料)", "宁波(磁性材料)", "深圳(电子材料)", "包头(稀土材料)"],
        "化工与制药类": ["上海(巴斯夫/陶氏)", "南京(扬子石化)", "宁波(镇海炼化)", "连云港(恒瑞医药)"],
        # 医学
        "临床医学类": ["北京(协和/北医)", "上海(复旦/交大附院)", "广州(中山医体系)", "成都(华西)"],
        "药学类": ["上海(张江药谷)", "苏州(BioBAY)", "北京(亦庄生物医药)", "连云港(恒瑞/正大天晴)"],
        # 法学
        "法学类": ["北京(最高法/部委/红圈所)", "上海(锦天城/方达)", "深圳(华为法务/腾讯法务)", "广州(广信君达)"],
        # 新闻传媒
        "新闻传播学类": ["北京(央视/新华社/字节)", "上海(澎湃/小红书/B站)", "长沙(湖南广电/芒果TV)", "杭州(阿里/网易)"],
        # 教育
        "教育学类": ["北京(北师大/部属院校)", "上海(华东师大)", "南京(南师大)", "武汉(华中师大)"],
        # 艺术
        "艺术学类": ["北京(798/央美)", "上海(西岸/PSA)", "杭州(国美)", "深圳(设计之都)"],
        # 基础学科
        "数学类": ["北京(中科院/北大/清华)", "上海(复旦/上交)", "合肥(中科大)", "杭州(阿里达摩院/之江实验室)"],
        "物理学类": ["北京(中科院物理所)", "合肥(中科大/量子中心)", "上海(上交/复旦)", "深圳(鹏城实验室)"],
        # 农学
        "植物生产类": ["北京(中国农科院)", "南京(南京农大)", "武汉(华中农大/隆平高科)", "三亚(南繁育种)"],
        # 航空航天
        "航空航天类": ["北京(航天科技/科工总部)", "西安(航天六院/西飞)", "上海(航天八院)", "成都(成飞/611所)"],
        # 外语
        "外国语言文学类": ["北京(外交部/国际组织)", "上海(外企/领馆)", "广州(外贸/广交会)", "深圳(出海企业)"],
    }

    # Match by subcategory first
    cities = city_map.get(sub)
    if not cities:
        for key in city_map:
            if key in sub or sub in key:
                cities = city_map[key]
                break

    # Category fallback
    if not cities:
        cat_fallback = {
            "工学": ["深圳(硬件制造)", "上海(外资研发)", "北京(央企总部)", "苏州(制造基地)"],
            "理学": ["北京(中科院)", "上海(高校集群)", "合肥(国家实验室)", "杭州(互联网研究院)"],
            "医学": ["北京(协和/北医体系)", "上海(复旦/交大附院)", "广州(中山医体系)", "成都(华西医院)"],
            "经济学": ["上海(金融中心)", "北京(金融街)", "深圳(前海)", "杭州(数字金融)"],
            "管理学": ["上海(外企总部)", "北京(央企总部)", "深圳(民企总部)"],
            "法学": ["北京(司法/政府)", "上海(律所/法务)", "深圳(科技法务/合规)"],
            "文学": ["北京(文化传媒)", "上海(广告创意)", "杭州(互联网内容)", "长沙(文娱)"],
            "教育学": ["北京(高校/教科院)", "上海(国际学校)", "各省会城市(中小学编)"],
            "艺术学": ["北京(艺术创作)", "上海(设计产业)", "杭州(数字艺术)", "深圳(时尚)"],
            "农学": ["北京(农科院)", "南京(农大)", "长沙(隆平高科)", "海南(南繁基地)"],
            "历史学": ["北京(故宫/国博)", "西安(考古)", "南京(博物院)", "上海(文化遗产)"],
        }
        cities = cat_fallback.get(cat, ["北京(首都资源优势)", "上海(国际视野)", "深圳(创新活力)", "杭州(数字经济发展)"])

    return cities[:5]


# ═══════════════ 趋势历史数据修复 ═══════════════
def fix_trend_history(major):
    """修复不准确的 trend_history 数据"""
    mid = major.get("id", "")
    name = major.get("name", "")
    cat = major.get("category", "")
    sub = major.get("subcategory", "")

    # 土木工程: 应该在2008-2012年达到峰值(4万亿基建刺激)
    if mid == "civil":
        return {
            "2005": 6.2, "2006": 6.5, "2007": 6.8, "2008": 7.5, "2009": 8.2,
            "2010": 8.8, "2011": 8.5, "2012": 8.0, "2013": 7.5, "2014": 7.0,
            "2015": 6.5, "2016": 6.0, "2017": 5.5, "2018": 5.2, "2019": 4.8,
            "2020": 4.5, "2021": 4.2, "2022": 4.0, "2023": 3.8, "2024": 3.5,
            "2025": 3.3
        }
    # 建筑学: 类似土木但稍缓
    if mid == "architecture":
        return {
            "2005": 5.8, "2006": 6.2, "2007": 6.5, "2008": 7.0, "2009": 7.5,
            "2010": 8.0, "2011": 7.8, "2012": 7.5, "2013": 7.0, "2014": 6.5,
            "2015": 6.0, "2016": 5.5, "2017": 5.2, "2018": 4.8, "2019": 4.5,
            "2020": 4.2, "2021": 4.0, "2022": 3.8, "2023": 3.5, "2024": 3.3,
            "2025": 3.2
        }
    # 城乡规划
    if mid == "urbanplan":
        return {
            "2005": 5.5, "2006": 5.8, "2007": 6.2, "2008": 6.8, "2009": 7.2,
            "2010": 7.5, "2011": 7.2, "2012": 7.0, "2013": 6.8, "2014": 6.5,
            "2015": 6.0, "2016": 5.5, "2017": 5.2, "2018": 5.0, "2019": 4.8,
            "2020": 4.5, "2021": 4.5, "2022": 4.2, "2023": 4.0, "2024": 3.8,
            "2025": 3.8
        }
    # 给排水/水利
    if mid in ["watersupply", "hydraulic"]:
        return {
            "2005": 4.5, "2006": 4.8, "2007": 5.2, "2008": 6.0, "2009": 6.5,
            "2010": 7.0, "2011": 7.2, "2012": 7.0, "2013": 6.8, "2014": 6.5,
            "2015": 6.2, "2016": 6.0, "2017": 5.8, "2018": 5.5, "2019": 5.5,
            "2020": 5.8, "2021": 6.0, "2022": 6.2, "2023": 6.2, "2024": 6.0,
            "2025": 6.0
        }
    # 房地产相关
    if mid == "realestate":
        return {
            "2005": 5.0, "2006": 5.5, "2007": 6.0, "2008": 5.8, "2009": 7.0,
            "2010": 7.8, "2011": 7.5, "2012": 7.0, "2013": 7.0, "2014": 6.5,
            "2015": 6.5, "2016": 7.0, "2017": 6.8, "2018": 6.5, "2019": 6.0,
            "2020": 5.5, "2021": 5.0, "2022": 4.2, "2023": 3.5, "2024": 3.0,
            "2025": 2.8
        }
    # 会计学: 2015年左右为分水岭(会计证取消)，AI冲击加剧
    if mid == "accounting":
        return {
            "2005": 7.5, "2006": 7.8, "2007": 8.0, "2008": 8.2, "2009": 8.2,
            "2010": 8.5, "2011": 8.5, "2012": 8.3, "2013": 8.0, "2014": 7.8,
            "2015": 7.5, "2016": 7.2, "2017": 7.0, "2018": 6.8, "2019": 6.5,
            "2020": 6.2, "2021": 6.0, "2022": 5.8, "2023": 5.5, "2024": 5.3,
            "2025": 5.0
        }

    # 金融学: 2015年牛市峰值，之后监管趋严
    if mid == "finance":
        return {
            "2005": 5.5, "2006": 6.5, "2007": 7.5, "2008": 6.0, "2009": 6.5,
            "2010": 6.8, "2011": 6.5, "2012": 6.2, "2013": 6.5, "2014": 7.5,
            "2015": 8.5, "2016": 7.5, "2017": 7.2, "2018": 6.8, "2019": 6.5,
            "2020": 6.2, "2021": 6.0, "2022": 5.5, "2023": 5.2, "2024": 5.5,
            "2025": 5.5
        }

    # 计算机: 已有较好数据，微调2020-2025(互联网寒冬+AI冲击)
    if mid == "cs":
        return {
            "2005": 3.5, "2006": 4.0, "2007": 4.5, "2008": 4.8, "2009": 5.2,
            "2010": 5.5, "2011": 6.0, "2012": 6.5, "2013": 7.0, "2014": 7.5,
            "2015": 8.0, "2016": 8.5, "2017": 8.8, "2018": 9.0, "2019": 9.2,
            "2020": 9.0, "2021": 9.0, "2022": 8.2, "2023": 7.0, "2024": 6.2,
            "2025": 5.8
        }

    # 软件工程: 类似CS但更早受AI冲击
    if mid == "se":
        return {
            "2005": 3.0, "2006": 3.5, "2007": 4.0, "2008": 4.5, "2009": 5.0,
            "2010": 5.2, "2011": 5.8, "2012": 6.2, "2013": 6.8, "2014": 7.2,
            "2015": 7.8, "2016": 8.2, "2017": 8.5, "2018": 8.8, "2019": 9.0,
            "2020": 8.8, "2021": 8.5, "2022": 7.5, "2023": 6.2, "2024": 5.2,
            "2025": 4.5
        }

    # AI/数据科学: 近年爆发的专业
    if mid in ["ai", "datascience", "bigdata"]:
        return {
            "2005": 1.5, "2006": 1.8, "2007": 2.0, "2008": 2.2, "2009": 2.5,
            "2010": 2.8, "2011": 3.0, "2012": 3.5, "2013": 4.0, "2014": 4.5,
            "2015": 5.0, "2016": 5.8, "2017": 6.5, "2018": 7.5, "2019": 8.0,
            "2020": 8.5, "2021": 9.0, "2022": 9.2, "2023": 9.5, "2024": 9.5,
            "2025": 9.5
        }

    # 新能源/能源动力
    if mid in ["newenergy", "energy"]:
        return {
            "2005": 4.0, "2006": 4.2, "2007": 4.0, "2008": 4.2, "2009": 4.5,
            "2010": 4.5, "2011": 4.2, "2012": 3.8, "2013": 4.0, "2014": 4.2,
            "2015": 4.5, "2016": 4.8, "2017": 5.2, "2018": 5.5, "2019": 5.8,
            "2020": 7.0, "2021": 8.0, "2022": 8.5, "2023": 9.0, "2024": 9.2,
            "2025": 9.2
        }

    # 电气工程: 电网/新能源推动稳定上升
    if mid == "ee":
        return {
            "2005": 5.0, "2006": 5.2, "2007": 5.2, "2008": 5.5, "2009": 5.8,
            "2010": 6.0, "2011": 6.2, "2012": 6.2, "2013": 6.5, "2014": 6.5,
            "2015": 6.5, "2016": 6.8, "2017": 7.0, "2018": 7.2, "2019": 7.2,
            "2020": 7.5, "2021": 8.0, "2022": 8.5, "2023": 9.0, "2024": 9.2,
            "2025": 9.5
        }

    # 机械工程: 传统工科，经历过低谷后智能制造回升
    if mid == "mechanical":
        return {
            "2005": 7.0, "2006": 7.2, "2007": 7.2, "2008": 7.0, "2009": 6.5,
            "2010": 6.8, "2011": 6.5, "2012": 6.0, "2013": 5.5, "2014": 5.2,
            "2015": 5.0, "2016": 5.2, "2017": 5.5, "2018": 5.8, "2019": 6.0,
            "2020": 6.2, "2021": 6.5, "2022": 6.8, "2023": 7.0, "2024": 7.2,
            "2025": 7.2
        }

    # 临床医学: 长期稳定上升
    if mid == "medical":
        return {
            "2005": 6.5, "2006": 6.8, "2007": 7.0, "2008": 7.2, "2009": 7.5,
            "2010": 7.5, "2011": 7.8, "2012": 8.0, "2013": 8.0, "2014": 8.2,
            "2015": 8.2, "2016": 8.5, "2017": 8.5, "2018": 8.8, "2019": 8.8,
            "2020": 9.0, "2021": 9.2, "2022": 9.2, "2023": 9.2, "2024": 9.2,
            "2025": 9.2
        }

    # 基础学科(数学/物理/化学/生物): 近年AI/科技竞争提升价值
    if mid in ["math", "physics", "chemistry", "biology"]:
        base = {"math": 5.5, "physics": 5.0, "chemistry": 5.0, "biology": 4.5}
        return {
            "2005": base[mid]-0.5, "2006": base[mid]-0.3, "2007": base[mid], "2008": base[mid],
            "2009": base[mid]+0.2, "2010": base[mid]+0.3, "2011": base[mid]+0.5, "2012": base[mid]+0.5,
            "2013": base[mid]+0.3, "2014": base[mid]+0.2, "2015": base[mid]+0.2, "2016": base[mid]+0.5,
            "2017": base[mid]+0.8, "2018": base[mid]+1.0, "2019": base[mid]+1.2, "2020": base[mid]+1.5,
            "2021": base[mid]+1.8, "2022": base[mid]+2.0, "2023": base[mid]+2.2, "2024": base[mid]+2.5,
            "2025": base[mid]+2.8
        }

    # 法学: 长期稳定但竞争加剧
    if mid in ["law", "internationallaw"]:
        return {
            "2005": 6.5, "2006": 6.8, "2007": 7.0, "2008": 7.2, "2009": 7.5,
            "2010": 7.5, "2011": 7.8, "2012": 7.5, "2013": 7.2, "2014": 7.0,
            "2015": 7.0, "2016": 7.2, "2017": 7.5, "2018": 7.8, "2019": 7.8,
            "2020": 7.5, "2021": 7.2, "2022": 7.0, "2023": 6.8, "2024": 6.5,
            "2025": 6.5
        }

    return None  # 不需要修复的返回None


# ═══════════════ 趋势分析文本分离 ═══════════════
def split_trend_note(major):
    """将 trend_note 分离为 trend_analysis 和 history_note"""
    note = major.get("trend_note", "")
    if not note:
        return "", ""

    # 尝试按 "20年产业变迁" 或 "📅" 分割
    separators = ["\n\n📅", "\n📅", "📅 20年产业变迁:", "📅 20年产业变迁："]
    analysis = note
    history = ""

    for sep in separators:
        if sep in note:
            parts = note.split(sep, 1)
            analysis = parts[0].strip()
            history = (sep + parts[1]).strip() if len(parts) > 1 else ""
            break

    # 清理 analysis 部分，去掉趋势标签前缀的混乱格式
    # 通常格式是: "【上升期】具体分析内容..."
    # 简化: 保留趋势判断，清理正文
    return analysis, history


# ═══════════════ 院校推荐匹配 ═══════════════
def get_recommend_schools(major):
    """根据专业子类别匹配推荐院校"""
    sub = major.get("subcategory", "")
    cat = major.get("category", "")

    # 精确匹配
    if sub in UNIVERSITY_RECS:
        return UNIVERSITY_RECS[sub]

    # 模糊匹配
    for key in UNIVERSITY_RECS:
        if key in sub or sub in key:
            return UNIVERSITY_RECS[key]

    # 按学科门类回退
    cat_map = {
        "工学": "计算机类", "理学": "数学类", "医学": "临床医学类",
        "经济学": "经济学类", "管理学": "管理学类", "法学": "法学类",
        "文学": "新闻传播学类", "农学": "植物生产类",
        "教育学": "教育学类", "艺术学": "艺术学类", "历史学": "历史学类",
    }
    fallback = cat_map.get(cat)
    if fallback and fallback in UNIVERSITY_RECS:
        return UNIVERSITY_RECS[fallback]

    # 最终回退
    return {
        "bachelor": [{"name": "参考教育部学科评估", "note": "建议查看第五轮学科评估结果选择专业排名靠前的院校"}],
        "master": [{"name": "参考教育部学科评估", "note": "建议查看第五轮学科评估结果选择专业排名靠前的院校"}]
    }


# ═══════════════ 主程序 ═══════════════
def main():
    src = ROOT / "majors_full.json"
    dst = ROOT / "majors_full_v6.json"

    # 备份
    backup = ROOT / "majors_full_v5_backup.json"
    if not backup.exists():
        shutil.copy(src, backup)
        print(f"[backup] {backup.name} created")

    with open(src, "r", encoding="utf-8") as f:
        majors = json.load(f)

    print(f"[load] {len(majors)} majors loaded")

    fixed_count = 0
    degree_fixed = 0
    for m in majors:
        mid = m.get("id", "?")

        # 1. 分离 trend_note
        analysis, history = split_trend_note(m)
        m["trend_analysis"] = analysis
        m["history_note"] = history

        # 2. 添加精简AI分析
        m["ai_analysis"] = generate_ai_analysis(m)

        # 3. 添加详细适合人群
        m["match_detail"] = generate_match_detail(m)

        # 4. 添加推荐院校
        m["recommend_schools"] = get_recommend_schools(m)

        # 5. 修复 trend_history
        fixed_history = fix_trend_history(m)
        if fixed_history:
            m["trend_history"] = fixed_history
            fixed_count += 1
            print(f"  [fix] {mid}:{m['name']} trend_history updated")

        # 6. 生成本硕就业差异
        if differentiate_degree_data(m):
            degree_fixed += 1

        # 7. 添加学生建议
        m["student_advice"] = generate_student_advice(m)

        # 8. 添加城市推荐
        m["recommend_cities"] = get_city_recommendations(m)

    print(f"[done] {fixed_count} trend_history fixes applied")
    print(f"[done] {degree_fixed} majors with auto-generated bachelor/master differences")
    print(f"[done] All {len(majors)} majors enriched with ai_analysis, match_detail, recommend_schools, student_advice, recommend_cities")

    # 写入
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(majors, f, ensure_ascii=False, indent=2)

    print(f"[write] {dst.name} ({dst.stat().st_size/1024:.0f} KB)")

    # 验证
    with open(dst, "r", encoding="utf-8") as f:
        test = json.load(f)
    print(f"[verify] {len(test)} majors in output, JSON valid")

if __name__ == "__main__":
    main()

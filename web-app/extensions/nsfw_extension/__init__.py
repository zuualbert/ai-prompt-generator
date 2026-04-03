# -*- coding: utf-8 -*-
"""
NSFW Extension - NSFW 内容生成拓展包
包含姿态、身材、表情、服装等 NSFW 相关的 prompt 词汇

使用方法：
1. 将此文件夹复制到 extensions/ 目录
2. 重启 Web 应用
3. 拓展内容将自动出现在模板库和词库中
"""

# 风格预设（会添加到风格选择器）
styles = [
    {"name": "NSFW - 写实色情", "category": "NSFW"},
    {"name": "NSFW - 动漫色情", "category": "NSFW"},
    {"name": "NSFW - 调教", "category": "NSFW"},
    {"name": "NSFW - 群交", "category": "NSFW"},
]

# 词库（会添加到词库面板）
words = [
    {
        "category": "NSFW - 姿态",
        "words": [
            {"zh": "裸体", "en": "nude, naked, bare skin"},
            {"zh": "半裸", "en": "partially nude, topless, bottomless"},
            {"zh": "跪姿", "en": "kneeling, on knees"},
            {"zh": "四肢着地", "en": "on all fours, doggy style position"},
            {"zh": "躺着", "en": "lying down, reclining"},
            {"zh": "张开双腿", "en": "spread legs, open legs, leg spread"},
            {"zh": "翘臀", "en": "ass up, butt in the air, arched back"},
            {"zh": "骑乘位", "en": "cowgirl position, straddling"},
            {"zh": "后入式", "en": "from behind, doggy style"},
            {"zh": "M 字开腿", "en": "M open legs, M spread"},
            {"zh": "屈体", "en": "bending over, bent over"},
            {"zh": "捆绑", "en": "bondage, tied up, restrained"},
            {"zh": "手铐", "en": "handcuffed, wrist restraint"},
            {"zh": "蒙眼", "en": "blindfold, covered eyes"},
        ]
    },
    {
        "category": "NSFW - 身材",
        "words": [
            {"zh": "大胸", "en": "large breasts, big boobs, huge breasts"},
            {"zh": "巨乳", "en": "gigantic breasts, massive boobs"},
            {"zh": "小胸", "en": "small breasts, petite boobs"},
            {"zh": "下垂胸", "en": "sagging breasts, natural sag"},
            {"zh": "细腰", "en": "slim waist, narrow waist"},
            {"zh": "宽臀", "en": "wide hips, childbearing hips"},
            {"zh": "肥臀", "en": "large ass, big butt, huge buttocks"},
            {"zh": "丰满", "en": "curvy, voluptuous, thick"},
            {"zh": "苗条", "en": "slim, slender, thin"},
            {"zh": "肌肉", "en": "muscular, toned, fit"},
            {"zh": "肥胖", "en": "chubby, fat, obese"},
            {"zh": "瘦弱", "en": "skinny, bony, underweight"},
            {"zh": "白虎", "en": "barely visible pubic hair, smooth pubic area"},
            {"zh": "阴毛", "en": "pubic hair, pussy hair"},
        ]
    },
    {
        "category": "NSFW - 表情",
        "words": [
            {"zh": "淫荡表情", "en": "lewd expression, erotic face, aroused"},
            {"zh": "高潮", "en": "orgasm, climax, ecstatic expression"},
            {"zh": "翻白眼", "en": "eyes rolled back, white eyes, rolled back eyes"},
            {"zh": "吐舌头", "en": "tongue out, sticking tongue out"},
            {"zh": "流口水", "en": "drooling, saliva, drool"},
            {"zh": "脸红", "en": "blushing, flushed face, embarrassed"},
            {"zh": "流泪", "en": "tearing up, crying, tears"},
            {"zh": "痛苦表情", "en": "painful expression, suffering face"},
            {"zh": "愉悦表情", "en": "pleased expression, happy face, blissful"},
            {"zh": "诱惑表情", "en": "seductive look, alluring expression, tempting"},
            {"zh": "空洞眼神", "en": "empty eyes, glazed eyes, dead inside look"},
            {"zh": "咬嘴唇", "en": "biting lip, lip bite"},
        ]
    },
    {
        "category": "NSFW - 服装",
        "words": [
            {"zh": "全裸", "en": "completely nude, total nudity, stark naked"},
            {"zh": "内衣", "en": "lingerie, underwear, intimates"},
            {"zh": "蕾丝内衣", "en": "lace lingerie, lace underwear"},
            {"zh": "丁字裤", "en": "thong, G-string"},
            {"zh": "比基尼", "en": "bikini, swimwear"},
            {"zh": "丝袜", "en": "pantyhose, stockings, thigh highs"},
            {"zh": "吊带袜", "en": "garter belt, suspenders"},
            {"zh": "校服", "en": "school uniform, sailor suit"},
            {"zh": "护士服", "en": "nurse uniform, nurse outfit"},
            {"zh": "女仆装", "en": "maid outfit, maid costume"},
            {"zh": "兔女郎", "en": "bunny girl, playboy bunny"},
            {"zh": "旗袍", "en": "cheongsam, qipao, Chinese dress"},
            {"zh": "紧身衣", "en": "bodysuit, tight fitting clothes"},
            {"zh": "透明衣服", "en": "see-through clothes, transparent clothing"},
            {"zh": "破损衣服", "en": "torn clothes, ripped clothing, broken clothes"},
        ]
    },
    {
        "category": "NSFW - 行为",
        "words": [
            {"zh": "自慰", "en": "masturbation, fingering herself, touching herself"},
            {"zh": "口交", "en": "oral sex, blowjob, fellatio"},
            {"zh": "乳交", "en": "paizuri, titfuck, breast sex"},
            {"zh": "手淫", "en": "handjob, manual stimulation"},
            {"zh": "插入", "en": "penetration, penetrating, being penetrated"},
            {"zh": "射精", "en": "cumming, ejaculation, orgasm"},
            {"zh": "内射", "en": "creampie, cum inside, internal ejaculation"},
            {"zh": "颜射", "en": "facial, cum on face, facial cumshot"},
            {"zh": "精液", "en": "cum, semen, sperm"},
            {"zh": "潮吹", "en": "squirting, female ejaculation"},
            {"zh": "爱抚", "en": "caressing, fondling, stroking"},
            {"zh": "接吻", "en": "kissing, french kiss, tongue kiss"},
        ]
    },
]

# 模板
templates = []


def register():
    """注册拓展包"""
    return {
        'name': 'nsfw_extension',
        'styles': styles,
        'words': words,
        'templates': templates
    }

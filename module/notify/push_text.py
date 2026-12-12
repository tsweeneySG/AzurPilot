"""OnePush 文案。en-US 走英文，其余语言保持现有中文。

启动器通知不经过这里。游戏 OCR 出来的舰名、委托名原样保留。
"""

from module.config.utils import LANGUAGES, read_file

# 黄币补充任务的英文名，只用于 OnePush。
COIN_TASK_EN = {
    'OpsiMeowfficerFarming': 'Meowfficer farming',
    'OpsiObscure': 'Obscure zones',
    'OpsiAbyssal': 'Abyssal zones',
    'OpsiStronghold': 'Siren strongholds',
}

_MESSAGES = {
    'task_success': {
        'zh': ('[AzurPilot] <{instance}> {task} 成功',
               '<{instance}> 任务 {task} —— 成功'),
        'en': ('[AzurPilot] <{instance}> {task} Success',
               '<{instance}> Task {task} — Success'),
    },
    'task_recoverable': {
        'zh': ('[AzurPilot] <{instance}> {task} 成功（有可恢复错误需关注）',
               '<{instance}> 任务 {task} —— 成功（有可恢复错误需关注）'),
        'en': ('[AzurPilot] <{instance}> {task} Success (recoverable error, check logs)',
               '<{instance}> Task {task} — Success (recoverable error, check logs)'),
    },
    'task_failed': {
        'zh': ('[AzurPilot] <{instance}> {task} 失败',
               '<{instance}> 任务 {task} —— 失败'),
        'en': ('[AzurPilot] <{instance}> {task} Failed',
               '<{instance}> Task {task} — Failed'),
    },
    'emulator_offline': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 模拟器离线 - 正在尝试重启模拟器'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Emulator offline — restarting the emulator'),
    },
    'emulator_restart_ok': {
        'zh': ('AzurPilot <{instance}> 提示',
               '<{instance}> 模拟器重启成功，已重新上线'),
        'en': ('AzurPilot <{instance}> notice',
               '<{instance}> Emulator restart succeeded and it is back online'),
    },
    'emulator_restart_fail': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 本次模拟器重启失败，调度器将继续尝试恢复'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Emulator restart failed this time. The scheduler will keep trying'),
    },
    'emulator_restart_unconfirmed': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 本次重启未能确认模拟器上线，调度器将继续尝试恢复'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Emulator did not confirm it is online. The scheduler will keep trying'),
    },
    'game_not_running': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 游戏未运行 - 将自动重启游戏'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Game is not running — it will be restarted'),
    },
    'game_stuck': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 游戏卡住 - 将自动重启游戏'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Game is stuck — it will be restarted'),
    },
    'game_client_error': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 游戏客户端错误 - 将自动重启游戏'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Game client error — it will be restarted'),
    },
    'page_unknown': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 无法识别页面 - 将自动重启游戏'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Unrecognized page — the game will be restarted'),
    },
    'script_error_retry': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> ScriptError - 将尝试重启恢复 ({count}/3)'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> ScriptError — restarting to recover ({count}/3)'),
    },
    'script_error_stop': {
        'zh': ('AzurPilot <{instance}> 崩溃',
               '<{instance}> ScriptError (连续 {count} 次)'),
        'en': ('AzurPilot <{instance}> crashed',
               '<{instance}> ScriptError ({count} in a row)'),
    },
    'human_takeover': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 需要人工介入 - 正在尝试自动重启恢复'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Human takeover needed — trying an automatic restart'),
    },
    'auto_search_failed': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 自动搜索设置失败 - 将自动重启游戏'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Auto-search setup failed — the game will be restarted'),
    },
    'unexpected_error': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 发生异常 - 正在尝试自动重启恢复'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Unexpected error — trying an automatic restart'),
    },
    'sensitive_stop': {
        'zh': ('AzurPilot <{instance}> 敏感任务出错',
               '<{instance}> 敏感任务 `{task}` 出错，AzurPilot 已停止运行\n{error}'),
        'en': ('AzurPilot <{instance}> sensitive task failed',
               '<{instance}> Sensitive task `{task}` failed. AzurPilot has stopped.\n{error}'),
    },
    'restart_limit': {
        'zh': ('AzurPilot <{instance}> 任务恢复次数已达上限',
               '<{instance}> 任务 {display}（{task}）重启模拟器 {count} 次后仍未成功，'
               '已延后至 {when}。请检查错误日志和截图。'),
        'en': ('AzurPilot <{instance}> task recovery limit reached',
               '<{instance}> Task {display} ({task}) still failed after {count} emulator restarts. '
               'Postponed until {when}. Check the error log and screenshots.'),
    },
    'force_restart': {
        'zh': ('AzurPilot <{instance}> 警告',
               '<{instance}> 任务 `{task}` 连续失败 {failed} 次，将强制重启恢复'),
        'en': ('AzurPilot <{instance}> warning',
               '<{instance}> Task `{task}` failed {failed} times in a row. Forcing a restart to recover'),
    },
    'ap_changed': {
        'zh': ('[AzurPilot <{instance}>] 行动力出现变化！',
               '总行动力: {total_ap}'),
        'en': ('[AzurPilot <{instance}>] Action points changed',
               'Total action points: {total_ap}'),
    },
    'ap_changed_up': {
        'zh': ('[AzurPilot <{instance}>] 行动力出现变化！',
               '总行动力: {total_ap} 上涨{delta}行动力'),
        'en': ('[AzurPilot <{instance}>] Action points changed',
               'Total action points: {total_ap}, up {delta}'),
    },
    'ap_changed_down': {
        'zh': ('[AzurPilot <{instance}>] 行动力出现变化！',
               '总行动力: {total_ap} 下跌{delta}行动力'),
        'en': ('[AzurPilot <{instance}>] Action points changed',
               'Total action points: {total_ap}, down {delta}'),
    },
    'ap_and_coins_low': {
        'zh': ('[AzurPilot <{instance}>] 智能调度- 黄币与行动力双重不足',
               '黄币: {coins}，补黄币阈值: {coin_target}\n'
               '总行动力 {total_ap} 不足 (需要 {need})\n推迟任务'),
        'en': ('[AzurPilot <{instance}>] Smart schedule — coins and action points both low',
               'Operation coins: {coins}, coin target: {coin_target}\n'
               'Total action points {total_ap} are below the required {need}\nTask postponed'),
    },
    'ap_low': {
        'zh': ('[AzurPilot <{instance}>] 智能调度- 行动力不足',
               '总行动力 {total_ap} 低于最低保留 {reserve}，推迟任务'),
        'en': ('[AzurPilot <{instance}>] Smart schedule — action points low',
               'Total action points {total_ap} are below the reserve {reserve}. Task postponed'),
    },
    'no_coin_task': {
        'zh': ('[AzurPilot <{instance}>] 智能调度- 未启用黄币补充任务',
               '请至少启用耄耋相接、隐秘海域、深渊坐标或塞壬要塞中的一项'),
        'en': ('[AzurPilot <{instance}>] Smart schedule — no coin task enabled',
               'Enable at least one of Meowfficer farming, Obscure zones, Abyssal zones, or Siren strongholds'),
    },
    'coin_task_proxy': {
        'zh': ('[AzurPilot <{instance}>] 智能调度- 已代理执行黄币补充任务',
               '黄币: {coins}，补黄币阈值: {coin_target}\n'
               '总行动力: {total_ap} (需要 {need})\n'
               '已代理执行一轮{task}获取黄币'),
        'en': ('[AzurPilot <{instance}>] Smart schedule — coin task ran',
               'Operation coins: {coins}, coin target: {coin_target}\n'
               'Total action points: {total_ap} (need {need})\n'
               'Ran one round of {task} to refill coins'),
    },
    'overflow_meow': {
        'zh': ('[AzurPilot <{instance}>] 防止行动力溢出 - 已执行耄耋相接',
               '{coin_status}\n'
               '总行动力 {total_ap} 低于补黄币保留 {need}\n'
               '已由 OpsiScheduling 执行一轮耄耋相接清理当前行动力 {current_ap}'),
        'en': ('[AzurPilot <{instance}>] Action point overflow — Meowfficer farming ran',
               '{coin_status}\n'
               'Total action points {total_ap} are below the coin-task reserve {need}\n'
               'OpsiScheduling ran one Meowfficer farming round and spent current action points {current_ap}'),
    },
    'month_end_done': {
        'zh': ('[AzurPilot <{instance}>] 智能调度- 月末清理行动力完成',
               '月末清理行动力已完成\n'
               '总行动力: {total_ap} (保留值 {reserve})\n'
               '当前行动力: {current_ap}'),
        'en': ('[AzurPilot <{instance}>] Smart schedule — month-end action point cleanup finished',
               'Month-end action point cleanup finished\n'
               'Total action points: {total_ap} (reserve {reserve})\n'
               'Current action points: {current_ap}'),
    },
    'hazard_ap_low': {
        'zh': ('[AzurPilot <{instance}>] 侵蚀 1 - 行动力低于最低保留',
               '总行动力 {total_ap} 低于最低保留 {reserve}，已推迟任务'),
        'en': ('[AzurPilot <{instance}>] Corrosion 1 — action points below reserve',
               'Total action points {total_ap} are below the reserve {reserve}. Task postponed'),
    },
    'exp_report_failed': {
        'zh': ('舰船经验检测失败', '<{instance}>\n\n{report}'),
        'en': ('Ship EXP check failed', '<{instance}>\n\n{report}'),
    },
    'exp_report': {
        'zh': ('舰船经验检测报告', '<{instance}>\n\n{report}'),
        'en': ('Ship EXP report', '<{instance}>\n\n{report}'),
    },
    'leveling_passed': {
        'zh': ('练级检查通过',
               '<{instance}> {task} 已达到等级限制 {level}。'),
        'en': ('Leveling check passed',
               '<{instance}> {task} reached the level limit {level}.'),
    },
    'custom_leveling_passed': {
        'zh': ('自定义舰位练级检查通过',
               '<{instance}> 自定义舰位 {positions} 已达到等级限制 {level}。'),
        'en': ('Custom slot leveling check passed',
               '<{instance}> Custom slots {positions} reached the level limit {level}.'),
    },
    'auto_formation_done': {
        'zh': ('大世界自动配队完成',
               '<{instance}>\n\n已更换舰位: {positions}\n\n自动配队冷却时间: {hours} 小时'),
        'en': ('Operation Siren auto-formation complete',
               '<{instance}>\n\nSlots changed: {positions}\n\nAuto-formation cooldown: {hours} hours'),
    },
    'auto_formation_error': {
        'zh': ('大世界自动配队错误',
               '<{instance}>\n\n自动配队执行失败: {error}\n\n已禁用自动配队功能，请检查后手动启用。'),
        'en': ('Operation Siren auto-formation error',
               '<{instance}>\n\nAuto-formation failed: {error}\n\nAuto-formation is now disabled. Check it, then enable it manually.'),
    },
    'handover_conflict': {
        'zh': ('AzurPilot <{instance}> 功能冲突',
               '<{instance}> 作战委托未结束，{task} 无法出击，已推迟到 {target}'),
        'en': ('AzurPilot <{instance}> feature conflict',
               '<{instance}> Operation handover is still running. {task} cannot sortie and was postponed until {target}'),
    },
    'commission_reward': {
        'zh': ('AzurPilot <{instance}> 委托获得奖励喵！',
               '本次获得钻石 * {gems}{stats}'),
        'en': ('AzurPilot <{instance}> commission reward',
               'Gems this run: {gems}{stats}'),
    },
    'commission_reward_top': {
        'zh': ('AzurPilot <{instance}> 委托获得顶级奖励喵！',
               '本次获得钻石 * {gems}{stats}'),
        'en': ('AzurPilot <{instance}> top commission reward',
               'Gems this run: {gems}{stats}'),
    },
    'commission_reward_huge': {
        'zh': ('AzurPilot <{instance}> 大成功！！！委托获得顶级奖励喵！',
               '本次获得钻石 * {gems}{stats}'),
        'en': ('AzurPilot <{instance}> huge success — top commission reward',
               'Gems this run: {gems}{stats}'),
    },
    'gem_commission_started': {
        'zh': ('AzurPilot <{instance}> 新的钻石委托开始执行', '{body}'),
        'en': ('AzurPilot <{instance}> gem commission started', '{body}'),
    },
    'secretary_before': {
        'zh': ('AzurPilot <{instance}> 秘书舰提醒',
               '好感度已达到可获取上限。\n\n当前秘书舰：{name}\n等级：Lv{level}\n好感度：{favor}\n{group}\n\n开始执行秘书舰更换。'),
        'en': ('AzurPilot <{instance}> secretary reminder',
               'Affinity has reached the reward cap.\n\nCurrent secretary: {name}\nLevel: Lv{level}\nAffinity: {favor}\n{group}\n\nStarting secretary replacement.'),
    },
    'secretary_after': {
        'zh': ('AzurPilot <{instance}> 秘书舰更换完成',
               '秘书舰更换成功！\n\n原秘书舰：{old}\n新秘书舰：{name}\n等级：Lv{level}\n好感度：{favor}\n\n更换方式：{method}\n{group}\n下次检查时间：{when}'),
        'en': ('AzurPilot <{instance}> secretary replaced',
               'Secretary replaced.\n\nPrevious secretary: {old}\nNew secretary: {name}\nLevel: Lv{level}\nAffinity: {favor}\n\nMethod: {method}\n{group}\nNext check: {when}'),
    },
}


def resolve_notify_language(data=None):
    """读取部署语言。嵌套的 Deploy.Webui.Language 优先于缺失的顶层键。

    Args:
        data (dict | None): 已解析的 deploy.yaml。省略时从磁盘读取。

    Returns:
        str: LANGUAGES 中的语言代码。无法识别时返回 zh-CN。
    """
    if data is None:
        try:
            data = read_file('./config/deploy.yaml')
        except Exception:
            return 'zh-CN'
    if not isinstance(data, dict):
        return 'zh-CN'
    lang = data.get('Language')
    if not isinstance(lang, str) or not lang:
        deploy = data.get('Deploy')
        webui = deploy.get('Webui') if isinstance(deploy, dict) else None
        if isinstance(webui, dict):
            lang = webui.get('Language')
    if not isinstance(lang, str) or lang not in LANGUAGES:
        return 'zh-CN'
    return lang


def onepush_uses_english(lang=None):
    """OnePush 是否使用英文文案。只有 en-US 为真。"""
    if lang is None:
        lang = resolve_notify_language()
    return lang == 'en-US'


def onepush_text(message_id, lang=None, **fields):
    """按当前 OnePush 语言渲染标题和正文。

    Args:
        message_id (str): _MESSAGES 中的键。
        lang (str | None): 指定语言。省略时读部署配置。
        **fields: 模板字段。

    Returns:
        tuple[str, str]: (title, content)。
    """
    if lang is None:
        lang = resolve_notify_language()
    bucket = 'en' if lang == 'en-US' else 'zh'
    title, body = _MESSAGES[message_id][bucket]
    return title.format(**fields), body.format(**fields)


def coin_task_label_en(task_name, fallback):
    """黄币任务的英文显示名。未知任务退回调用方给出的名字。"""
    return COIN_TASK_EN.get(task_name, fallback)

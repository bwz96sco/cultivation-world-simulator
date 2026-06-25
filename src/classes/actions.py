from __future__ import annotations

import json
import os
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from src.classes.core.avatar import Avatar

from src.classes.action.registry import ActionRegistry
from src.classes.action.param_options import build_param_options
# 确保在收集注册表前加载所有动作模块（含 mutual actions）
import src.classes.action  # noqa: F401
import src.classes.mutual_action  # noqa: F401


ALL_ACTION_CLASSES = list(ActionRegistry.all())
ALL_ACTUAL_ACTION_CLASSES = list(ActionRegistry.all_actual())
ALL_ACTION_NAMES = [cls.__name__ for cls in ALL_ACTION_CLASSES]
ALL_ACTUAL_ACTION_NAMES = [cls.__name__ for cls in ALL_ACTUAL_ACTION_CLASSES]


def _build_action_info(action, avatar: "Avatar" | None = None):
    info = {
        "desc": action.get_desc(),
        "require": action.get_requirements(),
    }
    if hasattr(action, 'PARAMS') and action.PARAMS:
        info["params"] = action.PARAMS
        if avatar is not None:
            param_options = build_param_options(action, avatar)
            if param_options:
                info["param_options"] = param_options

    cd = int(getattr(action, "ACTION_CD_MONTHS", 0) or 0)
    if cd > 0:
        info["cd_months"] = cd
    return info

def get_action_infos(avatar: "Avatar" | None = None) -> Dict[str, Any]:
    """
    动态获取当前语言环境下的动作描述信息。
    如果提供了 avatar，则会过滤掉该角色绝对不可能执行的动作。
    """
    infos = {}
    for action_cls in ALL_ACTUAL_ACTION_CLASSES:
        if avatar is not None:
            # 实例化动作以检查是否可能执行
            action_inst = action_cls(avatar, avatar.world)
            if not action_inst.can_possibly_start():
                continue
        infos[action_cls.__name__] = _build_action_info(action_cls, avatar=avatar)
    return infos

def get_action_infos_str(avatar: "Avatar" | None = None) -> str:
    """
    获取JSON格式的动作描述字符串
    """
    infos = get_action_infos(avatar)
    if os.environ.get("CWS_COMPACT_ACTION_INFOS", "").strip().lower() in {"1", "true", "yes", "on"}:
        infos = _compact_action_infos(infos)
    return json.dumps(infos, ensure_ascii=False, indent=2)


def _compact_action_infos(infos: Dict[str, Any]) -> Dict[str, Any]:
    compact = {}
    for name, info in infos.items():
        item = {
            "desc": _short_text(info.get("desc", "")),
            "require": _short_text(info.get("require", "")),
        }
        if "params" in info:
            item["params"] = info["params"]
        if "cd_months" in info:
            item["cd_months"] = info["cd_months"]
        compact[name] = item
    return compact


def _short_text(value: object, limit: int = 80) -> str:
    text = str(value or "").replace("\n", " ").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + "..."

# 为了兼容性保留 ACTION_INFOS_STR，但请注意这可能是旧的（导入时的快照），不会随语言切换更新
# 建议使用 get_action_infos_str() 获取最新语言的描述
ACTION_INFOS = get_action_infos()
ACTION_INFOS_STR = json.dumps(ACTION_INFOS, ensure_ascii=False, indent=2)

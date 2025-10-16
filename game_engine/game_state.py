# game_engine/game_state.py
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import numpy as np
import json
from datetime import datetime

class FactorType(Enum):
    """十二因子类型枚举"""
    MYDEI = "万敌"        # 烧血反击特化 [火种：纷争]
    HYACINE = "风堇"      # 治疗辅助特化 [火种：天空]  
    TRIBBIE = "缇宝"      # 空间移动特化 [火种：门径]
    AGLAEA = "阿格莱雅"   # 高速召唤特化 [火种：浪漫]
    ANAXA = "那刻夏"      # 多段攻击特化 [火种：理性]  
    CASTORICE = "遐蝶"    # 烧血爆发特化 [火种：死亡]
    CIPHER = "赛飞儿"     # 高速追击特化 [火种：诡计]
    HYSILENS = "海瑟音"   # 持续伤害特化 [火种：海洋]  
    CERYDRA = "刻律德菈"  # 战技辅助特化 [火种：律法]
    TERRAE = "丹恒腾荒"   # 护盾召唤特化 [火种：大地]
    EVERNIGHT = "长夜月"  # 召唤辅助特化 [火种：忘却]  
    PHAINON = "白厄"      # 变身跑条特化 [火种：负世]

@dataclass
class FactorAttributes:
    """因子属性配置"""
    base_attack: float = 10.0
    base_defense: float = 10.0
    base_health: float = 100.0
    base_healing: float = 10.0
    base_mobility: float = 10.0
    base_perception: float = 10.0
    special_ability: str = ""
    growth_rates: Dict[str, float] = None
    
    def __post_init__(self):
        if self.growth_rates is None:
            self.growth_rates = {
                'attack': 1.0, 'defense': 1.0, 'health': 1.0,
                'healing': 1.0, 'mobility': 1.0, 'perception': 1.0
            }

class FactorDevelopment:
    """因子发展状态"""
    def __init__(self, factor_type: FactorType, name: str, spark_type: str):
        self.factor_type = factor_type
        self.name = name
        self.spark_type = spark_type  # 火种类型
        self.level = 1
        self.experience = 0.0
        self.attributes = self._get_base_attributes()
        self.skills = self._get_initial_skills()
        self.current_location = (0.0, 0.0)
        self.destination = None
        self.travel_progress = 0.0
        self.travel_speed = 1.0
        self.development_path = []
        self.is_alive = True
        self.special_charges = 3  # 特殊能力使用次数
        self.buffs = []
        self.debuffs = []
        
    def _get_base_attributes(self) -> Dict[str, float]:
        """根据因子类型获取基础属性"""
        base_configs = {
            FactorType.MYDEI: FactorAttributes(
                base_attack=25, base_health=120, base_defense=15,
                special_ability="burn_blood_counter",
                growth_rates={'attack': 2.0, 'health': 1.5, 'defense': 1.3}
            ),
            FactorType.HYACINE: FactorAttributes(
                base_healing=30, base_health=110, base_defense=12,
                special_ability="sky_healing", 
                growth_rates={'healing': 2.5, 'health': 1.2, 'defense': 1.1}
            ),
            FactorType.TRIBBIE: FactorAttributes(
                base_mobility=35, base_perception=20,
                special_ability="pathway_teleport",
                growth_rates={'mobility': 3.0, 'perception': 2.0, 'attack': 0.8}
            ),
            FactorType.AGLAEA: FactorAttributes(
                base_attack=18, base_mobility=25,
                special_ability="romantic_summon",
                growth_rates={'attack': 1.8, 'mobility': 2.2, 'healing': 1.2}
            ),
            FactorType.ANAXA: FactorAttributes(
                base_attack=22, base_mobility=18,
                special_ability="rational_multi_attack",
                growth_rates={'attack': 2.2, 'mobility': 1.5, 'defense': 1.0}
            ),
            # 其他因子配置...
            # TODO
        }
        
        config = base_configs.get(self.factor_type, FactorAttributes())
        return {
            'attack': config.base_attack,
            'defense': config.base_defense,
            'health': config.base_health,
            'healing': config.base_healing,
            'mobility': config.base_mobility,
            'perception': config.base_perception
        }
    
    def _get_initial_skills(self) -> List[str]:
        """获取初始技能"""
        skill_map = {
            FactorType.MYDEI: ["血怒反击", "燃烧意志", "终末冲击"],
            FactorType.HYACINE: ["天愈术", "风之守护", "生命礼赞"],
            FactorType.TRIBBIE: ["空间跳跃", "门径穿梭", "维度折叠"],
            FactorType.AGLAEA: ["浪漫召唤", "速攻指令", "爱心爆弹"],
            FactorType.ANAXA: ["理性分析", "多段连击", "精确打击"],
            FactorType.CASTORICE: ["死亡绽放", "血蝶之舞", "终末华尔兹"],
            FactorType.CIPHER: ["诡计突袭", "速度爆发", "暗影追击"],
            FactorType.HYSILENS: ["海洋之歌", "潮汐波动", "深海压力"],
            FactorType.CERYDRA: ["律法审判", "战技强化", "秩序领域"],
            FactorType.TERRAE: ["大地守护", "护盾召唤", "岩壁防御"],
            FactorType.EVERNIGHT: ["忘却之月", "召唤增幅", "暗夜庇护"],
            FactorType.PHAINON: ["负世变身", "跑条加速", "形态切换"]
        }
        return skill_map.get(self.factor_type, ["基础攻击", "基础防御"])
    
    def use_special_ability(self) -> bool:
        """使用特殊能力"""
        if self.special_charges > 0:
            self.special_charges -= 1
            return True
        return False
    
    def level_up(self):
        """升级因子"""
        self.level += 1
        growth_config = self._get_base_attributes().growth_rates
        
        for attr, value in self.attributes.items():
            if attr in growth_config:
                self.attributes[attr] += growth_config[attr] * 5
        
        # 学习新技能
        if self.level in [5, 10, 15, 20]:
            new_skill = f"{self.factor_type.value}专属技能Lv{self.level}"
            if new_skill not in self.skills:
                self.skills.append(new_skill)
        
        self.experience = 0
        return f"{self.name} 升级到 {self.level} 级! 学会了新技能!"
    
    def move_to(self, destination: Tuple[float, float]):
        """移动到目标位置"""
        self.destination = destination
        self.travel_progress = 0.0
    
    def update_travel(self, delta_time: float):
        """更新移动进度"""
        if self.destination and self.travel_progress < 1.0:
            self.travel_progress += delta_time * self.attributes['mobility'] * 0.01
            if self.travel_progress >= 1.0:
                self.current_location = self.destination
                self.destination = None
                self.travel_progress = 0.0
                return True  # 到达目的地
        return False

class WorldEvent:
    """世界事件定义"""
    def __init__(self, name: str, trigger_time: int, location: Tuple[float, float], 
                 duration: int, rewards: Dict, requirements: Dict, description: str = ""):
        self.name = name
        self.trigger_time = trigger_time
        self.location = location
        self.duration = duration
        self.rewards = rewards
        self.requirements = requirements
        self.description = description
        self.participants = []
        self.active = False
        self.start_time = None
        self.completed = False
    
    def activate(self, current_time: int):
        """激活事件"""
        if not self.active and current_time >= self.trigger_time:
            self.active = True
            self.start_time = current_time
            return True
        return False
    
    def update(self, current_time: int):
        """更新事件状态"""
        if self.active and not self.completed:
            if current_time >= self.start_time + self.duration:
                self.complete()
                return True
        return False
    
    def complete(self):
        """完成事件"""
        self.active = False
        self.completed = True
        return self.rewards

class GameWorld:
    """游戏世界状态管理"""
    def __init__(self):
        self.factors = []
        self.laigushi = LaigushiState()
        self.iron_curtain_progress = 0
        self.current_cycle = 0
        self.current_time = 0
        self.total_time = 1000
        self.events = []
        self.titan_events = self._init_titan_events()
        self.game_log = []
        
    def _init_titan_events(self) -> Dict:
        """初始化泰坦事件"""
        return {
            "sky_titan": WorldEvent(
                name="天空泰坦讨伐",
                trigger_time=300,
                location=(50, 50),
                duration=50,
                rewards={"health": 100, "healing": 50, "special_buff": "titan_slayer"},
                requirements={"min_level": 10},
                description="传说中的天空泰坦出现在云端，击败它可获得强大的力量"
            ),
            "earth_titan": WorldEvent(
                name="大地泰坦觉醒", 
                trigger_time=600,
                location=(30, 70),
                duration=60,
                rewards={"defense": 80, "health": 120},
                requirements={"min_level": 15},
                description="沉睡的大地泰坦苏醒，它的力量足以改变战局"
            )
            # 其它泰坦事件
            # TODO
        }
    
    def add_factor(self, factor: FactorDevelopment):
        """添加因子到世界"""
        self.factors.append(factor)
        self._log_event(f"{factor.name} 加入了翁法罗斯世界")
    
    def update_world(self, delta_time: float):
        """更新世界状态"""
        self.current_time += delta_time
        
        # 更新因子移动
        for factor in self.factors:
            if factor.update_travel(delta_time):
                self._log_event(f"{factor.name} 到达了目的地")
        
        # 检查并激活事件
        for event in self.events + list(self.titan_events.values()):
            if event.activate(int(self.current_time)):
                self._log_event(f"事件触发: {event.name}")
        
        # 更新活跃事件
        for event in self.events + list(self.titan_events.values()):
            if event.update(int(self.current_time)):
                rewards = event.complete()
                self._log_event(f"事件完成: {event.name}, 奖励: {rewards}")
        
        # 检查铁幕进度
        if self.current_time >= self.total_time:
            self.iron_curtain_progress += 10
            self._log_event(f"铁幕进度增加! 当前: {self.iron_curtain_progress}%")
    
    def _log_event(self, message: str):
        """记录游戏事件"""
        log_entry = {
            "timestamp": self.current_time,
            "message": message,
            "cycle": self.current_cycle
        }
        self.game_log.append(log_entry)
        print(f"[Cycle {self.current_cycle}] {message}")

class LaigushiState:
    """来古士状态"""
    def __init__(self):
        self.health = 10000
        self.attack = 500
        self.defense = 300
        self.level = 50
        self.skills = ["暗影冲击", "灵魂撕裂", "末日预言"]
        self.is_awakened = False
        
    def take_damage(self, damage: float):
        """承受伤害"""
        actual_damage = max(0, damage - self.defense * 0.1)
        self.health -= actual_damage
        return actual_damage
    
    def awaken(self):
        """觉醒形态"""
        if not self.is_awakened and self.health <= 3000:
            self.is_awakened = True
            self.attack *= 1.5
            self.defense *= 1.3
            return True
        return False
    
# 铁墓状态
# TODO
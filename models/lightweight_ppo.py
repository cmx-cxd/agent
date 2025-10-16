# models/lightweight_ppo.py
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical

class LightweightFactorNetwork(nn.Module):
    """轻量级因子决策网络"""
    def __init__(self, input_dim=64, hidden_dim=128, output_dim=24):
        super().__init__()
        
        # 特征编码层
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU()
        )
        
        # 策略头
        self.policy_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU(),
            nn.Linear(hidden_dim // 4, output_dim),
            nn.Softmax(dim=-1)
        )
        
        # 价值头
        self.value_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU(),
            nn.Linear(hidden_dim // 4, 1)
        )
    
    def forward(self, x):
        encoded = self.encoder(x)
        policy = self.policy_head(encoded)
        value = self.value_head(encoded)
        return policy, value

class MemoryOptimizedPPO:
    """显存优化的PPO训练器"""
    def __init__(self, factor_types, lr=1e-4, gamma=0.99, clip_epsilon=0.2):
        self.agents = {
            factor_type: LightweightFactorNetwork() 
            for factor_type in factor_types
        }
        self.optimizers = {
            factor_type: optim.Adam(agent.parameters(), lr=lr)
            for factor_type, agent in self.agents.items()
        }
        self.gamma = gamma
        self.clip_epsilon = clip_epsilon
        
    def update(self, experiences):
        """分批更新以减少显存占用"""
        total_loss = 0
        
        for factor_type, agent in self.agents.items():
            agent_experiences = [e for e in experiences if e['factor_type'] == factor_type]
            
            if not agent_experiences:
                continue
                
            # 小批量训练
            batch_size = 32
            for i in range(0, len(agent_experiences), batch_size):
                batch = agent_experiences[i:i+batch_size]
                loss = self._compute_ppo_loss(agent, batch)
                
                self.optimizers[factor_type].zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(agent.parameters(), 0.5)
                self.optimizers[factor_type].step()
                
                total_loss += loss.item()
                
        return total_loss
# web_interface/app.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import asyncio
import json
from typing import Dict, List
import uvicorn

from game_engine.game_state import GameWorld
from training.training_controller import TrainingController
from narrative.story_generator import OnpharosStoryteller

class OnpharosWebApp:
    """翁法罗斯Web应用"""
    
    def __init__(self):
        self.app = FastAPI(title="翁法罗斯传奇十二因子", version="1.0.0")
        self.setup_middleware()
        self.setup_routes()
        
        # 初始化核心组件
        self.game_world = GameWorld()
        self.training_controller = TrainingController({
            'factor_types': list(self.game_world.factors),
            'episodes_per_cycle': 5,
            'max_steps_per_episode': 200
        })
        self.storyteller = OnpharosStoryteller()
        
        # WebSocket连接管理
        self.connections: List[WebSocket] = []
        
        # 训练状态
        self.is_training = False
        self.current_cycle = 0
    
    def setup_middleware(self):
        """设置中间件"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def setup_routes(self):
        """设置路由"""
        # 静态文件
        self.app.mount("/static", StaticFiles(directory="web_interface/static"), name="static")
        
        # API路由
        self.app.get("/")(self.serve_homepage)
        self.app.get("/api/status")(self.get_system_status)
        self.app.post("/api/training/start")(self.start_training)
        self.app.post("/api/training/stop")(self.stop_training)
        self.app.get("/api/factors")(self.get_factors_status)
        self.app.get("/api/narrative/{cycle}")(self.get_narrative)
        self.app.websocket("/ws")(self.websocket_endpoint)
    
    async def serve_homepage(self) -> HTMLResponse:
        """服务主页"""
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>翁法罗斯传奇十二因子</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #1a1a2e; color: #fff; }
                .container { max-width: 1200px; margin: 0 auto; }
                .header { text-align: center; margin-bottom: 30px; }
                .controls { display: flex; gap: 10px; margin-bottom: 20px; }
                button { padding: 10px 20px; background: #162447; color: white; border: none; border-radius: 5px; cursor: pointer; }
                button:hover { background: #1f4068; }
                .status-panel { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
                .panel { background: #1f4068; padding: 15px; border-radius: 8px; }
                #log-output { height: 300px; overflow-y: auto; background: #000; padding: 10px; border-radius: 5px; }
                .factor-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
                .factor-card { background: #162447; padding: 10px; border-radius: 5px; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>翁法罗斯传奇十二因子</h1>
                    <p>AI驱动的多智能体训练平台</p>
                </div>
                
                <div class="controls">
                    <button onclick="startTraining()">开始训练</button>
                    <button onclick="stopTraining()">停止训练</button>
                    <button onclick="clearLogs()">清空日志</button>
                </div>
                
                <div class="status-panel">
                    <div class="panel">
                        <h3>系统状态</h3>
                        <div id="system-status">等待连接...</div>
                    </div>
                    
                    <div class="panel">
                        <h3>训练信息</h3>
                        <div id="training-info">未开始训练</div>
                    </div>
                </div>
                
                <div class="panel">
                    <h3>因子状态</h3>
                    <div class="factor-grid" id="factor-grid"></div>
                </div>
                
                <div class="panel">
                    <h3>实时日志</h3>
                    <div id="log-output"></div>
                </div>
            </div>
            
            <script>
                let ws = null;
                
                function connectWebSocket() {
                    ws = new WebSocket(`ws://${window.location.host}/ws`);
                    
                    ws.onmessage = function(event) {
                        const data = JSON.parse(event.data);
                        handleWebSocketMessage(data);
                    };
                    
                    ws.onclose = function() {
                        setTimeout(connectWebSocket, 3000);
                    };
                }
                
                function handleWebSocketMessage(data) {
                    if (data.type === 'system_status') {
                        document.getElementById('system-status').innerHTML = `
                            <p>当前轮回: ${data.cycle}</p>
                            <p>铁幕进度: ${data.iron_curtain}%</p>
                            <p>训练状态: ${data.training_status}</p>
                        `;
                    }
                    else if (data.type === 'factor_update') {
                        updateFactorGrid(data.factors);
                    }
                    else if (data.type === 'log_message') {
                        addLogMessage(data.message);
                    }
                    else if (data.type === 'training_info') {
                        document.getElementById('training-info').innerHTML = `
                            <p>性能: ${(data.performance * 100).toFixed(1)}%</p>
                            <p>平均奖励: ${data.avg_reward.toFixed(2)}</p>
                            <p>生存率: ${(data.survival_rate * 100).toFixed(1)}%</p>
                        `;
                    }
                }
                
                function updateFactorGrid(factors) {
                    const grid = document.getElementById('factor-grid');
                    grid.innerHTML = factors.map(factor => `
                        <div class="factor-card">
                            <strong>${factor.name}</strong><br>
                            等级: ${factor.level}<br>
                            生命: ${factor.health.toFixed(1)}<br>
                            位置: (${factor.x.toFixed(1)}, ${factor.y.toFixed(1)})
                        </div>
                    `).join('');
                }
                
                function addLogMessage(message) {
                    const logOutput = document.getElementById('log-output');
                    logOutput.innerHTML += `<div>${new Date().toLocaleTimeString()}: ${message}</div>`;
                    logOutput.scrollTop = logOutput.scrollHeight;
                }
                
                function startTraining() {
                    fetch('/api/training/start', { method: 'POST' });
                }
                
                function stopTraining() {
                    fetch('/api/training/stop', { method: 'POST' });
                }
                
                function clearLogs() {
                    document.getElementById('log-output').innerHTML = '';
                }
                
                // 初始化连接
                connectWebSocket();
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
    
    async def get_system_status(self):
        """获取系统状态"""
        return {
            "cycle": self.current_cycle,
            "iron_curtain": self.game_world.iron_curtain_progress,
            "training_status": "训练中" if self.is_training else "已停止",
            "factors_count": len(self.game_world.factors),
            "active_connections": len(self.connections)
        }
    
    async def start_training(self):
        """开始训练"""
        if self.is_training:
            return {"status": "already_running"}
        
        self.is_training = True
        asyncio.create_task(self._training_loop())
        
        await self._broadcast_message({
            "type": "log_message",
            "message": "训练开始"
        })
        
        return {"status": "started"}
    
    async def stop_training(self):
        """停止训练"""
        self.is_training = False
        await self._broadcast_message({
            "type": "log_message", 
            "message": "训练停止"
        })
        return {"status": "stopped"}
    
    async def get_factors_status(self):
        """获取因子状态"""
        factors_data = []
        for factor in self.game_world.factors:
            factors_data.append({
                "name": factor.name,
                "type": factor.factor_type.value,
                "level": factor.level,
                "health": factor.attributes['health'],
                "x": factor.current_location[0],
                "y": factor.current_location[1],
                "alive": factor.is_alive
            })
        
        return factors_data
    
    async def get_narrative(self, cycle: int):
        """获取轮回叙事"""
        # 这里应该从存储中获取，暂时返回示例
        return {
            "cycle": cycle,
            "narrative": self.storyteller.generate_cycle_narrative({
                "cycle_number": cycle,
                "iron_curtain_progress": self.game_world.iron_curtain_progress,
                "victory": False,
                "factor_stories": [],
                "key_events": []
            })
        }
    
    async def websocket_endpoint(self, websocket: WebSocket):
        """WebSocket端点"""
        await websocket.accept()
        self.connections.append(websocket)
        
        try:
            # 发送初始状态
            await websocket.send_json({
                "type": "system_status",
                "cycle": self.current_cycle,
                "iron_curtain": self.game_world.iron_curtain_progress,
                "training_status": "训练中" if self.is_training else "已停止"
            })
            
            # 保持连接
            while True:
                await websocket.receive_text()
                
        except WebSocketDisconnect:
            self.connections.remove(websocket)
    
    async def _training_loop(self):
        """训练循环"""
        while self.is_training:
            try:
                # 运行训练周期
                cycle_results = await self.training_controller.run_training_cycle(
                    self.game_world, self.current_cycle
                )
                
                # 更新状态
                self.current_cycle += 1
                
                # 广播更新
                await self._broadcast_updates(cycle_results)
                
                # 短暂暂停
                await asyncio.sleep(1)
                
            except Exception as e:
                await self._broadcast_message({
                    "type": "log_message",
                    "message": f"训练错误: {str(e)}"
                })
                await asyncio.sleep(5)
    
    async def _broadcast_updates(self, cycle_results: Dict):
        """广播更新到所有客户端"""
        # 系统状态
        await self._broadcast_message({
            "type": "system_status",
            "cycle": self.current_cycle,
            "iron_curtain": self.game_world.iron_curtain_progress,
            "training_status": "训练中"
        })
        
        # 因子状态
        factors_data = await self.get_factors_status()
        await self._broadcast_message({
            "type": "factor_update",
            "factors": factors_data
        })
        
        # 训练信息
        await self._broadcast_message({
            "type": "training_info",
            "performance": cycle_results.get('overall_performance', 0),
            "avg_reward": cycle_results.get('average_reward', 0),
            "survival_rate": cycle_results.get('average_survival_rate', 0)
        })
        
        # 日志消息
        if 'episode_results' in cycle_results:
            last_episode = cycle_results['episode_results'][-1]
            await self._broadcast_message({
                "type": "log_message",
                "message": f"轮回 {self.current_cycle} 完成 - 奖励: {last_episode.get('total_reward', 0):.1f}"
            })
    
    async def _broadcast_message(self, message: Dict):
        """广播消息到所有客户端"""
        disconnected = []
        for connection in self.connections:
            try:
                await connection.send_json(message)
            except:
                disconnected.append(connection)
        
        # 移除断开连接的客户端
        for connection in disconnected:
            self.connections.remove(connection)

def run_web_app(host: str = "0.0.0.0", port: int = 8000):
    """运行Web应用"""
    app = OnpharosWebApp()
    uvicorn.run(app.app, host=host, port=port)

if __name__ == "__main__":
    run_web_app()
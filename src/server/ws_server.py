"""
WebSocket server for Arkham Horror LCG multiplayer.
Run with: python -m src.server.ws_server
"""

import asyncio
import json
import uuid
from typing import Dict, Set, Optional, List
from dataclasses import dataclass, field

from src.engine import (
    Phase, PhaseStep, GameState, Investigator, Location, Enemy, ChaosBag,
    ActionType, ActionResult, execute_action, create_game, Card, ChaosTokenType
)


@dataclass
class Player:
    """Represents a connected player."""
    player_id: str
    name: str
    room_id: Optional[str] = None
    ws = None


@dataclass
class Room:
    """A multiplayer game room."""
    room_id: str
    name: str
    host_id: str
    players: List[Player] = field(default_factory=list)
    game_state: Optional[GameState] = None
    phase: str = "lobby"  # lobby, playing, ended


class GameServer:
    """WebSocket game server for Arkham Horror LCG."""

    def __init__(self):
        self.rooms: Dict[str, Room] = {}
        self.clients: Dict[str, Player] = {}

    async def handle_connection(self, ws):
        """Handle a new WebSocket connection."""
        player_id = str(uuid.uuid4())[:8]
        player = Player(player_id=player_id, ws=ws)
        self.clients[player_id] = player

        try:
            await ws.send(json.dumps({
                'type': 'connected',
                'player_id': player_id,
            }))

            async for message in ws:
                try:
                    data = json.loads(message)
                    response = await self.handle_message(player, data)
                    if response:
                        await ws.send(json.dumps(response))
                except json.JSONDecodeError:
                    await ws.send(json.dumps({'type': 'error', 'message': 'Invalid JSON'}))
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            self.disconnect_client(player_id)

    async def handle_message(self, player: Player, data: Dict) -> Optional[Dict]:
        """Handle a message from a client."""
        msg_type = data.get('type')
        payload = data.get('data', {})

        if msg_type == 'create_room':
            room_id = str(uuid.uuid4())[:8]
            room = Room(
                room_id=room_id,
                name=payload.get('room_name', 'Game Room'),
                host_id=player.player_id,
            )
            room.players.append(player)
            player.room_id = room_id
            player.name = payload.get('player_name', f'Player_{player.player_id[:4]}')
            self.rooms[room_id] = room

            return {
                'type': 'room_created',
                'room': {
                    'id': room_id,
                    'name': room.name,
                    'players': [{'id': p.player_id, 'name': p.name} for p in room.players],
                }
            }

        elif msg_type == 'join_room':
            room_id = payload.get('room_id')
            if room_id not in self.rooms:
                return {'type': 'error', 'message': 'Room not found'}

            room = self.rooms[room_id]
            if len(room.players) >= 4:
                return {'type': 'error', 'message': 'Room is full'}

            player.room_id = room_id
            player.name = payload.get('player_name', f'Player_{player.player_id[:4]}')
            room.players.append(player)

            return {
                'type': 'room_joined',
                'room': {
                    'id': room_id,
                    'name': room.name,
                    'players': [{'id': p.player_id, 'name': p.name} for p in room.players],
                }
            }

        elif msg_type == 'list_rooms':
            available = [
                {'id': r.room_id, 'name': r.name, 'players': len(r.players)}
                for r in self.rooms.values()
                if r.phase == 'lobby'
            ]
            return {'type': 'room_list', 'rooms': available}

        elif msg_type == 'start_game':
            if not player.room_id or self.rooms[player.room_id].host_id != player.player_id:
                return {'type': 'error', 'message': 'Only host can start'}

            room = self.rooms[player.room_id]
            investigators = [{'code': '01001'}] * len(room.players)
            game = create_game(investigators)
            room.game_state = game
            room.phase = 'playing'

            return {
                'type': 'game_started',
                'game_state': game.to_dict()
            }

        elif msg_type == 'action':
            if not player.room_id:
                return {'type': 'error', 'message': 'Not in a room'}

            room = self.rooms[player.room_id]
            if room.phase != 'playing' or not room.game_state:
                return {'type': 'error', 'message': 'Game not in progress'}

            action_data = payload.get('action', {})
            action_type_str = action_data.get('type', 'move')

            try:
                action_type = ActionType(action_type_str)
            except ValueError:
                return {'type': 'error', 'message': f'Unknown action: {action_type_str}'}

            result = execute_action(room.game_state, action_type, player.player_id, action_data.get('data', {}))

            return {
                'type': 'action_result',
                'result': {
                    'success': result.success,
                    'message': result.message,
                    'test_result': result.test_result,
                    'token': result.token,
                    'token_value': result.token_value,
                },
                'game_state': room.game_state.to_dict()
            }

        elif msg_type == 'get_state':
            if not player.room_id:
                return {'type': 'error', 'message': 'Not in a room'}

            room = self.rooms[player.room_id]
            if room.game_state:
                return {'type': 'game_state', 'game_state': room.game_state.to_dict()}
            return {'type': 'error', 'message': 'No active game'}

        elif msg_type == 'leave':
            if player.room_id and player.room_id in self.rooms:
                room = self.rooms[player.room_id]
                room.players = [p for p in room.players if p.player_id != player.player_id]
                if not room.players:
                    del self.rooms[player.room_id]
                player.room_id = None
            return {'type': 'left_room'}

        return {'type': 'error', 'message': 'Unknown message type'}

    def disconnect_client(self, player_id: str):
        """Handle client disconnection."""
        if player_id in self.clients:
            player = self.clients[player_id]
            if player.room_id and player.room_id in self.rooms:
                room = self.rooms[player.room_id]
                room.players = [p for p in room.players if p.player_id != player_id]
                if room.players:
                    room.host_id = room.players[0].player_id
                else:
                    del self.rooms[player.room_id]
            del self.clients[player_id]


def run_server(host: str = '0.0.0.0', port: int = 8765):
    """Run the WebSocket server."""
    from aiohttp import web

    server = GameServer()

    async def websocket_handler(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        await server.handle_connection(ws)
        return ws

    app = web.Application()
    app.router.add_get('/ws', websocket_handler)

    print(f"🎴 Arkham Horror LCG Server running on ws://{host}:{port}")
    print(f"WebSocket endpoint: ws://{host}:{port}/ws")
    web.run_app(app, host=host, port=port)


if __name__ == '__main__':
    import sys
    host = sys.argv[1] if len(sys.argv) > 1 else '0.0.0.0'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
    run_server(host, port)
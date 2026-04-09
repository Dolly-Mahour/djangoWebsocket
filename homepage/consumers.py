import json
from channels.generic.websocket import AsyncWebsocketConsumer

rooms = {}

class GameConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'game_{self.room_id}'

        if self.room_id not in rooms:
            rooms[self.room_id] = {
                "players": [],
                "turn": 1
            }

        room = rooms[self.room_id]

        if len(room["players"]) >= 2:
            await self.close()
            return

        self.player_number = len(room["players"]) + 1
        room["players"].append(self.channel_name)

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        print(f"Player {self.player_number} Connected Room: {self.room_id}")

        await self.send(text_data=json.dumps({
            "type": "player_assign",
            "player": self.player_number,
            "turn": room["turn"]
        }))

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "player_update",
                "data": {
                    "players_count": len(room["players"])
                }
            }
        )

        if len(room["players"]) == 2:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "game_start",
                    "data": {
                        "type": "start",
                        "turn": room["turn"]
                    }
                }
            )

    async def disconnect(self, close_code):
        room = rooms.get(self.room_id)

        if room:
            if self.channel_name in room["players"]:
                room["players"].remove(self.channel_name)

            print(f"Player Disconnected  Room: {self.room_id}")

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "player_update",
                    "data": {
                        "players_count": len(room["players"])
                    }
                }
            )

            if len(room["players"]) == 0:
                del rooms[self.room_id]

        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
        

    async def receive(self, text_data):
        data = json.loads(text_data)
        room = rooms.get(self.room_id)

        if not room:
            return

        if data.get("player") != room["turn"]:
            print(" Wrong turn ignored")
            return

        room["turn"] = 2 if room["turn"] == 1 else 1

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'game_move',
                'data': {
                    "type": "move",
                    "row": data["row"],
                    "col": data["col"],
                    "player": data["player"],
                    "turn": room["turn"]
                }
            }
        )


    async def game_move(self, event):
        await self.send(text_data=json.dumps(event['data']))

    async def game_start(self, event):
        await self.send(text_data=json.dumps(event['data']))

    async def player_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "player_update",
            "players_count": event["data"]["players_count"]
        }))


    



        
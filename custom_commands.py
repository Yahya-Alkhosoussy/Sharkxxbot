import asyncio

import aiosqlite

from utils.core import CommandLevels

DB_PATH = "databases/chat_commands.db"


async def init_db():
    conn = await aiosqlite.connect(DB_PATH)
    await conn.execute("""CREATE TABLE IF NOT EXISTS commands
                (
                    id INTEGER PRIMARY KEY,
                    name TEXT, -- the name of the command
                    reply TEXT, -- what the bot should reply with
                    user_level TEXT, -- what's the minimum level the user needs in order to use it
                    active BOOLEAN, -- whether the command is active or not
                    streamer TEXT NOT NULL -- The streamer where this command should work in.\
                    UNIQUE(name, streamer)
                )""")
    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS standard_commands
        (
            id INTEGER PRIMARY KEY,
            name TEXT,
            reply TEXT,
            user_level TEXT,
            active BOOLEAN,
            streamer TEXT NOT NULL,
            UNIQUE(name, streamer)
        )
        """
    )
    await conn.commit()


"""
Expanding on user_level:

User level is the role of the user in the community, so for example are they just a viewer?
Are they a moderator? Are they the streamer themselves? Is it a sub only command?
"""


async def add_command(command_name: str, command_reply: str, user_level: str, streamer: str, active: bool = False):
    name = "!" + command_name
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute(
            "INSERT OR IGNORE INTO commands (name, reply, user_level, active, streamer) VALUES (?, ?, ?, ?, ?)",
            (name, command_reply, user_level, active, streamer),
        )
        await conn.commit()


async def edit_command_reply(command_id: int, command_reply: str):
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute("UPDATE commands SET reply=? WHERE id=?", (command_reply, command_id))
        await conn.commit()


async def check_for_command(command_name: str, channel: str) -> tuple[str, CommandLevels] | bool:
    async with aiosqlite.connect(DB_PATH) as conn:
        async with conn.execute(
            "SELECT reply, user_level FROM commands WHERE name=? AND active=? AND streamer=?", (command_name, True, channel)
        ) as cur:
            reply = await cur.fetchone()
            if reply:
                return reply[0], CommandLevels.parse(reply[1].lower())
    return False


async def get_command_list():
    async with aiosqlite.connect(DB_PATH) as conn:
        async with conn.execute("SELECT name, reply, user_level, active FROM commands") as cur:
            commands = await cur.fetchall()
            if commands:
                command_names: list[str] = []
                command_replies: list[str] = []
                command_user_levels: list[str] = []
                command_active: list[bool] = []
                for command in commands:
                    active = bool(command[3])
                    command_names.append(command[0])
                    command_replies.append(command[1])
                    command_user_levels.append(command[2])
                    command_active.append(active)
                return command_names, command_replies, command_user_levels, command_active
            return None


async def get_standard_command_by_name(name: str):
    async with aiosqlite.connect(DB_PATH) as conn:
        cur = await conn.execute("SELECT reply, user_level, active FROM standard_commands WHERE name=?", (name,))
        result = await cur.fetchone()
        if result is None:
            raise LookupError("Could not find requested command")
        return result[0], CommandLevels.parse(result[1]), bool(result[2])


asyncio.run(init_db())
if __name__ == "__main__":
    asyncio.run(add_command("hello", "hello there!", "everyone", "spiderbyte2007", True))
    print(asyncio.run(get_command_list()))

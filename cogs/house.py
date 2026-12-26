import os
import random
import datetime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands, tasks

import db

DEBUG = os.environ.get("DEBUG", "0").lower() in ("1", "true", "yes")

ARRIVAL_LINES = [
    "Someone is wandering outside the house.",
    "Footsteps are heard out in the yard.",
    "Someone is standing at the edge of the treeline, watching the windows.",
    "There's knocking at the door.",
]

def roll_call_time() -> datetime.time:
    """ROLL_CALL_TIME like '12:00' in the timezone ROLL_CALL_TZ (default UTC)."""
    hh, mm = os.environ.get("ROLL_CALL_TIME", "12:00").split(":")
    tz = ZoneInfo(os.environ.get("ROLL_CALL_TZ", "UTC"))
    return datetime.time(hour=int(hh), minute=int(mm), tzinfo=tz)

class House(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        self.daily_roll_call.change_interval(time=roll_call_time())
        self.daily_roll_call.start()

    async def cog_unload(self):
        self.daily_roll_call.cancel()

    # --- helpers -----------------------------------------------------------

    def survivor_count(self) -> int:
        return db.get_db().execute(
            "SELECT COUNT(*) FROM players WHERE name IS NOT NULL"
        ).fetchone()[0]

    def house_embed(self, title: str, description: str | None = None) -> discord.Embed:
        h = db.get_house()
        embed = discord.Embed(title=title, description=description, color=0x2B2D31)
        embed.add_field(name="Food", value=str(h["food"]))
        embed.add_field(name="Barricade", value=str(h["barricade"]))
        embed.add_field(name="Days survived", value=str(h["days_survived"]))
        embed.add_field(name="Survivors", value=str(self.survivor_count()))
        return embed

    def house_channel(self) -> discord.abc.Messageable | None:
        channel_id = os.environ.get("HOUSE_CHANNEL_ID")
        return self.bot.get_channel(int(channel_id)) if channel_id else None

    # --- roll call -----------------------------------------------------

    async def run_roll_call(self) -> bool:
        """Dinner, a new day, then post the house card. False if no channel is set up."""
        channel = self.house_channel()
        if channel is None:
            return False

        survivors = self.survivor_count()
        eaten = min(survivors, db.get_house()["food"])

        conn = db.get_db()
        conn.execute(
            "UPDATE house SET food = food - ?, days_survived = days_survived + 1 WHERE id = 1",
            (eaten,),
        )
        conn.execute("UPDATE players SET actions_left = ?", (db.DAILY_ACTIONS,))
        conn.commit()

        if survivors == 0:
            text = "The house is quiet. Nobody is here to eat."
        elif eaten < survivors:
            text = f"Not enough food for everyone tonight. {survivors - eaten} went hungry."
        else:
            text = f"Dinner. The house ate {eaten} food."

        days = db.get_house()["days_survived"]
        await channel.send(embed=self.house_embed(f"Roll call: day {days}", text))
        return True

    @tasks.loop(hours=24)
    async def daily_roll_call(self):
        await self.run_roll_call()

    @daily_roll_call.before_loop
    async def before_roll_call(self):
        await self.bot.wait_until_ready()

    # --- commands and events -----------------------------------------------

    @app_commands.command(name="house", description="See the state of the house")
    async def house(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self.house_embed("The House"), ephemeral=True)

    @commands.Cog.listener()
    async def on_arrival(self, user_id: int):
        """Fired by /character. Posts an anonymous line in the house channel."""
        channel = self.house_channel()
        if channel:
            await channel.send(random.choice(ARRIVAL_LINES))


async def setup(bot: commands.Bot):
    cog = House(bot)
    await bot.add_cog(cog)

    # /tick only exists when DEBUG is on, so it never shows up in a real run
    if DEBUG:
        @app_commands.command(name="tick", description="[debug] Force a roll call now")
        @app_commands.default_permissions(administrator=True)
        async def tick(interaction: discord.Interaction):
            ok = await cog.run_roll_call()
            msg = "Roll call posted." if ok else "Set HOUSE_CHANNEL_ID in .env first."
            await interaction.response.send_message(msg, ephemeral=True)
        bot.tree.add_command(tick, override=True)

        @app_commands.command(name="kill", description="[debug] Kill a character")
        @app_commands.describe(member="Who to kill (default: you)")
        @app_commands.default_permissions(administrator=True)
        async def kill(interaction: discord.Interaction, member: discord.Member | None = None):
            target = member or interaction.user
            player = db.get_player(target.id)
            if not player or not player["name"]:
                await interaction.response.send_message("No living character there.", ephemeral=True)
                return

            name = player["name"]
            db.kill_character(target.id)

            channel = cog.house_channel()
            if channel:
                await channel.send(f"**{name}** is dead.")
            await interaction.response.send_message(f"Killed {name}.", ephemeral=True)

        bot.tree.add_command(kill, override=True)
import os
import random

import discord
from discord import app_commands
from discord.ext import commands

import db

ARRIVAL_LINES = [
    "Someone is wandering outside the house.",
    "Footsteps are heard out in the yard.",
    "Someone is standing at the edge of the treeline, watching the windows.",
    "There's knocking at the door.",
]


class Colony(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="colony", description="See the state of the house")
    async def colony(self, interaction: discord.Interaction):
        c = db.get_colony()
        survivors = db.get_db().execute(
            "SELECT COUNT(*) FROM players WHERE name IS NOT NULL"
        ).fetchone()[0]

        embed = discord.Embed(title="The House", color=0x2B2D31)
        embed.add_field(name="Food", value=str(c["food"]))
        embed.add_field(name="Barricade", value=str(c["barricade"]))
        embed.add_field(name="Days survived", value=str(c["days_survived"]))
        embed.add_field(name="Survivors", value=str(survivors))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @commands.Cog.listener()
    async def on_arrival(self, user_id: int):
        """Fired by /character. Posts an anonymous line in the colony channel."""
        channel_id = os.environ.get("COLONY_CHANNEL_ID")
        if not channel_id:
            return
        channel = self.bot.get_channel(int(channel_id))
        if channel:
            await channel.send(random.choice(ARRIVAL_LINES))


async def setup(bot: commands.Bot):
    await bot.add_cog(Colony(bot))
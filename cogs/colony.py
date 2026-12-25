import discord
from discord import app_commands
from discord.ext import commands

import db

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


async def setup(bot: commands.Bot):
    await bot.add_cog(Colony(bot))
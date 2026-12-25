import discord
from discord import app_commands
from discord.ext import commands

import db


class Characters(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="character", description="Create or rename your survivor")
    @app_commands.describe(name="Your survivor's name")
    async def character(self, interaction: discord.Interaction, name: app_commands.Range[str, 2, 24]):
        conn = db.get_db()
        conn.execute(
            "INSERT INTO players (user_id, name) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET name = excluded.name",
            (interaction.user.id, name),
        )
        conn.commit()
        await interaction.response.send_message(f"You are now **{name}**.", ephemeral=True)
        self.bot.dispatch("arrival", interaction.user.id)   # <- add this
        await interaction.response.send_message(...)

    @app_commands.command(name="card", description="See your character card (only you can see it)")
    async def card(self, interaction: discord.Interaction):
        row = db.get_db().execute(
            "SELECT name, souls FROM players WHERE user_id = ?", (interaction.user.id,)
        ).fetchone()

        if not row or not row["name"]:
            await interaction.response.send_message(
                "You have no character yet. Use `/character`.", ephemeral=True
            )
            return

        embed = discord.Embed(title=row["name"], color=0x2B2D31)
        embed.add_field(name="Souls", value=str(row["souls"]))
        embed.add_field(name="Traits", value="???")
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Characters(bot))
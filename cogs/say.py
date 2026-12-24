import sqlite3
import discord
from discord import app_commands
from discord.ext import commands


class Say(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = sqlite3.connect("house.db")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS characters (
                user_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                avatar_url TEXT
            )
        """)
        self.db.commit()
        self.hooks: dict[int, discord.Webhook] = {}

    async def get_hook(self, channel) -> discord.Webhook:
        # Webhooks belong to the parent channel; threads post through it
        base = channel.parent if isinstance(channel, discord.Thread) else channel
        if base.id in self.hooks:
            return self.hooks[base.id]
        for h in await base.webhooks():
            if h.user and h.user.id == self.bot.user.id:
                self.hooks[base.id] = h
                return h
        h = await base.create_webhook(name="The House")
        self.hooks[base.id] = h
        return h

    @app_commands.command(name="character", description="Set your character's name and avatar")
    @app_commands.describe(name="Character name", avatar_url="Direct link to an image (optional)")
    async def character(self, interaction: discord.Interaction, name: str, avatar_url: str | None = None):
        self.db.execute(
            "INSERT INTO characters (user_id, name, avatar_url) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET name = excluded.name, avatar_url = excluded.avatar_url",
            (interaction.user.id, name[:32], avatar_url),
        )
        self.db.commit()
        await interaction.response.send_message(f"You are now **{name[:32]}**.", ephemeral=True)

    @app_commands.command(name="say", description="Speak as your character")
    async def say(self, interaction: discord.Interaction, message: str):
        row = self.db.execute(
            "SELECT name, avatar_url FROM characters WHERE user_id = ?",
            (interaction.user.id,),
        ).fetchone()
        if not row:
            await interaction.response.send_message("Make a character first with `/character`.", ephemeral=True)
            return

        name, avatar = row
        await interaction.response.defer(ephemeral=True)

        channel = interaction.channel
        hook = await self.get_hook(channel)
        kwargs = {"thread": channel} if isinstance(channel, discord.Thread) else {}

        await hook.send(
            content=message,
            username=name,
            avatar_url=avatar or discord.utils.MISSING,
            allowed_mentions=discord.AllowedMentions.none(),  # no @everyone abuse
            **kwargs,
        )
        await interaction.delete_original_response()


async def setup(bot: commands.Bot):
    await bot.add_cog(Say(bot))
import discord
from discord import app_commands
from discord.ext import commands

import db


class Say(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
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

    @app_commands.command(name="say", description="Speak as your character")
    async def say(self, interaction: discord.Interaction, message: str):
        row = db.get_db().execute(
            "SELECT name FROM players WHERE user_id = ?",
            (interaction.user.id,),
        ).fetchone()
        if not row or not row["name"]:
            await interaction.response.send_message("Make a character first with `/character`.", ephemeral=True)
            return

        name = row["name"]
        
        await interaction.response.defer(ephemeral=True)

        channel = interaction.channel
        hook = await self.get_hook(channel)
        kwargs = {"thread": channel} if isinstance(channel, discord.Thread) else {}

        await hook.send(
            content=message,
            username=name,
            # avatar_url=avatar or discord.utils.MISSING,
            allowed_mentions=discord.AllowedMentions.none(),  # no @everyone abuse
            **kwargs,
        )
        await interaction.delete_original_response()


async def setup(bot: commands.Bot):
    await bot.add_cog(Say(bot))
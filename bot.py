import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
GUILD = discord.Object(id=int(os.environ["GUILD_ID"]))

class HouseGame(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.default())

    async def setup_hook(self):
        self.tree.clear_commands(guild=None)
        await self.tree.sync()  # i think its still worth wiping so that new commands appear instantly

        await self.load_extension("cogs.say")
        await self.load_extension("cogs.characters")
        await self.load_extension("cogs.house")
        await self.load_extension("cogs.actions")
        self.tree.copy_global_to(guild=GUILD)
        synced = await self.tree.sync(guild=GUILD)
        print("Synced:", [c.name for c in synced])

bot = HouseGame()

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

@bot.tree.command(name="ping", description="Is the house still standing?")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Still here. For now.")

bot.run(os.environ["DISCORD_TOKEN"])
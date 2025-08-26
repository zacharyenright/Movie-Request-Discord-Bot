import discord
from discord.ext import commands
import logging
from dotenv import load_dotenv
import os
import aiohttp
import re

load_dotenv()
token = os.getenv('DISCORD_TOKEN')
OMDB_KEY = os.getenv("OMDB_API_KEY")
REQUESTS_CHANNEL_NAME = os.getenv("REQUESTS_CHANNEL", "movie-requests")
LIBRARY_CHANNEL_NAME = os.getenv("LIBRARY_CHANNEL", "library-updates")


handler = logging.FileHandler(filename='discord.log', encoding='utf=8', mode='w')

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)


@bot.event
async def on_ready():
    print("Succesfully loaded...")

@bot.event
async def on_member_join(member):
    await member.send(f"Welcome to Zachs Plex Request, {member.name}!")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if "cinema" in message.content.lower(): 
        await message.channel.send(file=discord.File('imgs/absolute_cinema.png'))
   
    if "good boy" in message.content.lower():
        for i in range(3):
            await message.channel.send("thank you")

    await bot.process_commands(message)

@bot.command()
async def hello(ctx):
    await ctx.send(f"Hello {ctx.author.mention}!")

def get_requests_channel(guild: discord.Guild) -> discord.TextChannel | None:
    for ch in guild.text_channels:
        if ch.name.lower() == REQUESTS_CHANNEL_NAME.lower():
            return ch
    return None

def get_library_channel(guild: discord.Guild) -> discord.TextChannel | None:
    for ch in guild.text_channels:
        if ch.name.lower() == LIBRARY_CHANNEL_NAME.lower():
            return ch
    return None

OMDB_URL = "https://www.omdbapi.com/"
async def fetch_movie_omdb(session, title: str, year: str | None = None):
        if not OMDB_KEY:
            return None

        params = {"t": title, "apikey": OMDB_KEY}
        if year:
            params["y"] = year  # <- the key that makes OMDb filter by year
        async with session.get(OMDB_URL, params=params) as resp:
            data = await resp.json()
            if data.get("Response") == "True":
                return data

@bot.command(name="request")
async def request_movie(ctx, *, movie_name: str = None):
    if not movie_name:
        return await ctx.send("Usage: '!request (movie name)'")

    # Grab optional 4-digit year at the end or in parentheses
    m = re.match(r"^(?P<title>.+?)\s*(?:\((?P<y1>\d{4})\)|\s+(?P<y2>\d{4}))?$", movie_name.strip())
    title = (m.group("title") if m else movie_name).strip()
    year  = m.group("y1") or (m.group("y2") if m else None)

    channel = get_requests_channel(ctx.guild)
    if channel is None:
        return await ctx.send(f"Could not find #{REQUESTS_CHANNEL_NAME}")
    
    async with ctx.channel.typing():
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                    info = await fetch_movie_omdb(session, title, year)   # <-- use title, year
    
    if not info:
        return await ctx.send(f"Could not find a movie titled '{movie_name}', sorry punk")

    embed = discord.Embed(
            title=f"{info['Title']} ({info['Year']})",
            description=info.get("Plot", "No plot available."),
            color=discord.Color.blurple(),
            )
    if info.get("Poster") and info["Poster"] != "N/A":
        embed.set_thumbnail(url=info["Poster"])

    await channel.send(f"Requested by {ctx.author.mention}", embed=embed)
    if ctx.channel.id != channel.id:
        await ctx.send(f"Posted in {channel.mention}")


@bot.command(name="added")
async def added_movies(ctx):
    channel = get_library_channel(ctx.guild)
    if channel is None:
        return await ctx.send(f"Could not find #{LIBRARY_CHANNEL_NAME}")

    print(channel)
    if ctx.channel.id != channel.id:
        await ctx.send(f"Posted in {channel.mention}")
    await channel.send("test")

bot.run(token, log_handler=handler, log_level=logging.DEBUG)


























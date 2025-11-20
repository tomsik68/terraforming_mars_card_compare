import marimo

__generated_with = "0.17.8"
app = marimo.App()


@app.cell
def _():
    from steam_web_api import Steam
    import pandas as pd
    return Steam, pd


@app.cell
def _():
    # Replace 'YOUR_API_KEY' with your actual Steam API key
    api_key = '70A099DC0591BD505F95F4D0FF50F071'

    # Dictionary with usernames and their Steam IDs
    steam_ids = {
        'Kubo': '76561198001626196', 
        'Nick': '76561198016624257', 
        'Ivo': '76561198018524755',
        'Filip': '76561198108280559',
        'Kika': '76561198019376903',
        'Marek': '76561197996808465',
        'Jasek': '76561197989335782'}
    return api_key, steam_ids


@app.cell
def _(Steam, api_key, pd, steam_ids):
    # Initialize the Steam API
    _steam = Steam(api_key)
    _user_games = {}
    # Dictionary to store games for each user
    user_playtimes = {}
    user_last_played = {}
    for _username, _steam_id in steam_ids.items():
        _owned_games = _steam.users.get_owned_games(steam_id=_steam_id)
    # Retrieve games for each user
        _games = _owned_games.get('games', [])
        _game_names = []  # Get owned games
        playtimes = {}
        for game in _games:
            game_name = game.get('name', f'Unknown Game ({game['appid']})')
            _game_names.append(game_name)
            playtimes[game_name] = game.get('playtime_forever', 0)
        _user_games[_username] = _game_names
        user_playtimes[_username] = playtimes  # Extract game names and playtimes
        try:
            recent_games = _steam.users.get_recently_played_games(steam_id=_steam_id)
            recent_games_list = recent_games.get('games', [])
            last_played = {}
            for game in recent_games_list:
                game_name = game.get('name', f'Unknown Game ({game['appid']})')
                last_played[game_name] = 'Within last 2 weeks'
            user_last_played[_username] = last_played
        except:  # Store game names and playtimes in dictionaries keyed by username
            user_last_played[_username] = {}
    _all_unique_games = sorted(set((game for _games in _user_games.values() for game in _games)))
    columns = []
    for _username in steam_ids.keys():  # Get recently played games to extract last played info
        columns.append(f'{_username} (Hours)')
        columns.append(f'{_username} (Last Played)')
    _df = pd.DataFrame(index=_all_unique_games, columns=columns)
    for _username in steam_ids.keys():
        playtimes = user_playtimes[_username]
        last_played_info = user_last_played[_username]
        _df[f'{_username} (Hours)'] = _df.index.map(lambda game: round(playtimes.get(game, 0) / 60, 2) if game in _user_games[_username] else 'Not Owned')
        _df[f'{_username} (Last Played)'] = _df.index.map(lambda game: last_played_info.get(game, 'Unknown') if game in _user_games[_username] else 'N/A')
    # Get all unique games across all users
    # Create DataFrame with usernames as columns and games as rows
    # For each username, create two columns: one for ownership/playtime and one for last played
    # Populate DataFrame with playtime and last played info
    print(_df)  # Store last played info (only available for games played in the last 2 weeks)  # Steam doesn't provide exact timestamps, only that it was played in the last 2 weeks  # Handle case where recently played games endpoint fails  # Convert minutes to hours and round to 2 decimal places  # Add last played info if available
    return


@app.cell
def _(Steam, api_key, pd, steam_ids):
    # Initialize the Steam API
    _steam = Steam(api_key)
    _user_games = {}
    # Dictionary to store games for each user
    for _username, _steam_id in steam_ids.items():
        _owned_games = _steam.users.get_owned_games(steam_id=_steam_id)
    # Retrieve games for each user
        _game_names = [game['name'] for game in _owned_games.get('games', [])]
        _user_games[_username] = _game_names
    _all_unique_games = sorted(set((game for _games in _user_games.values() for game in _games)))
    _df = pd.DataFrame(index=_all_unique_games, columns=steam_ids.keys())
    for _username, _games in _user_games.items():
        _df[_username] = _df.index.map(lambda x: 'Owned' if x in _games else 'Not Owned')  # Extract game names
    # Get all unique games across all users
    # Create DataFrame with usernames as columns and games as rows
    # Populate DataFrame indicating ownership status
    print(_df)  # Store game names in dictionary keyed by username
    return


if __name__ == "__main__":
    app.run()

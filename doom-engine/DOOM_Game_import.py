# DOOM for CODESYS Control for Linux SL, all of it in Structured Text.
# In CODESYS: Tools > Scripting > Execute Script File...
#
# The PLC only needs the game file doom1.wad in /var/opt/codesys/PlcLogic, and
#   for the wavetable music card also the instruments: TimGM6mb.sf2. Without
#   that file the music comes from the other card.
# Works in a project with an older version (updates it) and in one without.
# Adds or updates: the Standard, SysSocket, SysFile and SysMem libraries, the
#   types, GVL_Doom, GVL_DoomC, GVL_DoomTables, GVL_DoomText, GVL_DoomGame,
#   GVL_DoomGamePage, the functions Doom..., FB_Doom..., PRG_DoomGame and PRG_DoomGameServer
#   (both called by the task DoomGameTask, 4 ms), and PRG_DoomGameMusic
#   (called by the task DoomGameMusicTask, 10 ms, with a lower priority).
# The music is calculated on the PLC, by FB_DoomOplCard (AdLib and Sound Blaster)
#   or FB_DoomWaveCard (like the AWE32). The music card is GVL_DoomGame.eSoundCard,
#   you can also choose it on the web page. OFF costs no time.
# GVL_DoomGame.xSoundEffects turns the sound effects on and off, also on the page.
# The sound effects also come from doom1.wad. The browser loads them from the PLC.
# Removes what only older versions need: doomstep_cext, doomlink_cext,
#   FB_DoomRender.Slope, and the lists Doom, DoomC, DoomTables and DoomText.
#   Their new versions start with GVL_ and take their place in the project tree.
# Sorts everything into folders. What you moved to a folder yourself stays there.
# The game and the demo do not need each other. This script only touches the
#   game, and the music cards that both use (FB_DoomOpl, three ST_Opl... types,
#   FB_DoomWaveCard, FB_DoomWaveFile, ST_SoundFont, two ST_Wave... types, E_SoundCard). The demo has its own script: DOOM_Demo_import.py.
# Then it builds, and writes the messages to DOOM_Game_build.txt next to the
# project. It does not save the project, log in, or download anything.
# DOOM is made by id Software, 1993. This is made from doomgeneric, GPL.
# The music follows Nuked OPL3 1.8, Copyright (C) 2013-2020 Nuke.YKT (LGPL 2.1
#   or later), FluidSynth, Copyright (C) Peter Hanappe and others (LGPL 2.1 or
#   later), and Chocolate Doom, Copyright (C) 1993-1996 id Software and
#   2005-2014 Simon Howard (GPL 2 or later).
from __future__ import print_function
import os
import re
import scriptengine as se

OBJECTS = [
("dut", "anim_t", '''// A moving wall or floor picture
TYPE anim_t :
STRUCT
    xIstexture : BOOL;
    picnum : DINT;
    basepic : DINT;
    numpics : DINT;
    speed : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "button_t", '''// A pressed button that comes back
TYPE button_t :
STRUCT
    line : POINTER TO line_t;
    where : DINT;
    btexture : DINT;
    btimer : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ceiling_t", '''// A moving ceiling
TYPE ceiling_t :
STRUCT
    thinker : thinker_t;
    kind : DINT;
    sector : POINTER TO sector_t;
    bottomheight : DINT;
    topheight : DINT;
    speed : DINT;
    xCrush : BOOL;
    // 1 = up, 0 = waiting, -1 = down
    direction : DINT;
    // ID
    tag : DINT;
    olddirection : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "degenmobj_t", '''// A place
TYPE degenmobj_t :
STRUCT
    thinker : thinker_t; // not used for anything
    x : DINT;
    y : DINT;
    z : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "divline_t", '''// A line with a direction
TYPE divline_t :
STRUCT
    x : DINT;
    y : DINT;
    dx : DINT;
    dy : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "event_t", '''// A key
TYPE event_t :
STRUCT
    kind : DINT;
    data1 : DINT;
    data2 : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "fireflicker_t", '''// Light like a fire
TYPE fireflicker_t :
STRUCT
    thinker : thinker_t;
    sector : POINTER TO sector_t;
    count : DINT;
    maxlight : DINT;
    minlight : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "floormove_t", '''// A moving floor
TYPE floormove_t :
STRUCT
    thinker : thinker_t;
    kind : DINT;
    xCrush : BOOL;
    sector : POINTER TO sector_t;
    direction : DINT;
    newspecial : DINT;
    texture : INT;
    floordestheight : DINT;
    speed : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "glow_t", '''// A light that slowly changes
TYPE glow_t :
STRUCT
    thinker : thinker_t;
    sector : POINTER TO sector_t;
    minlight : DINT;
    maxlight : DINT;
    direction : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "intercept_t", '''// Something in the way of a shot or a look
TYPE intercept_t :
STRUCT
    frac : DINT; // along trace line
    xIsaline : BOOL;
    thing : POINTER TO mobj_t;
    line : POINTER TO line_t;
END_STRUCT
END_TYPE
''', None, None),
("dut", "lightflash_t", '''// A flashing light
TYPE lightflash_t :
STRUCT
    thinker : thinker_t;
    sector : POINTER TO sector_t;
    count : DINT;
    maxlight : DINT;
    minlight : DINT;
    maxtime : DINT;
    mintime : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "line_t", '''// A wall or a border between two rooms
TYPE line_t :
STRUCT
    // Vertices, from v1 to v2.
    v1 : POINTER TO vertex_t;
    v2 : POINTER TO vertex_t;
    // Precalculated v2 - v1 for side checking.
    dx : DINT;
    dy : DINT;
    // Animation related.
    flags : DWORD;
    special : INT;
    tag : INT;
    // Visual appearance: SideDefs.
    // sidenum[1] will be -1 if one sided
    arSidenum : ARRAY[0..1] OF INT;
    // Neat. Another bounding box, for the extent
    // of the LineDef.
    arBbox : ARRAY[0..3] OF DINT;
    // To aid move clipping.
    slopetype : DINT;
    // Front and back sector.
    // Note: redundant? Can be retrieved from SideDefs.
    frontsector : POINTER TO sector_t;
    backsector : POINTER TO sector_t;
    // if == validcount, already checked
    validcount : DINT;
    // thinker_t for reversable actions
    specialdata : POINTER TO BYTE;
    nIndex : DINT; // its own number
END_STRUCT
END_TYPE
''', None, None),
("dut", "maplinedef_t", '''// A wall, exactly as in the WAD
TYPE maplinedef_t :
STRUCT
    v1 : INT;
    v2 : INT;
    flags : INT;
    special : INT;
    tag : INT;
    // sidenum[1] will be -1 if one sided
    arSidenum : ARRAY[0..1] OF INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapnode_t", '''// A split of the level, exactly as in the WAD
TYPE mapnode_t :
STRUCT
    // Partition line from (x,y) to x+dx,y+dy)
    x : INT;
    y : INT;
    dx : INT;
    dy : INT;
    // Bounding box for each child,
    // clip against view frustum.
    arBbox : ARRAY[0..1] OF ARRAY[0..3] OF INT;
    // If NF_SUBSECTOR its a subsector,
    // else it's a node of another subtree.
    arChildren : ARRAY[0..1] OF WORD;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapsector_t", '''// A room, exactly as in the WAD
TYPE mapsector_t :
STRUCT
    floorheight : INT;
    ceilingheight : INT;
    arFloorpic : ARRAY[0..7] OF BYTE;
    arCeilingpic : ARRAY[0..7] OF BYTE;
    lightlevel : INT;
    special : INT;
    tag : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapseg_t", '''// A piece of wall, exactly as in the WAD
TYPE mapseg_t :
STRUCT
    v1 : INT;
    v2 : INT;
    angle : INT;
    linedef : INT;
    side : INT;
    offset : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapsidedef_t", '''// A side of a wall, exactly as in the WAD
TYPE mapsidedef_t :
STRUCT
    textureoffset : INT;
    rowoffset : INT;
    arToptexture : ARRAY[0..7] OF BYTE;
    arBottomtexture : ARRAY[0..7] OF BYTE;
    arMidtexture : ARRAY[0..7] OF BYTE;
    // Front sector, towards viewer.
    sector : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapsubsector_t", '''// A corner of a room, exactly as in the WAD
TYPE mapsubsector_t :
STRUCT
    numsegs : INT;
    // Index of first one, segs are stored sequentially.
    firstseg : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapthing_t", '''// A thing, exactly as in the WAD
TYPE mapthing_t :
STRUCT
    x : INT;
    y : INT;
    angle : INT;
    kind : INT;
    options : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mapvertex_t", '''// A point, exactly as in the WAD
TYPE mapvertex_t :
STRUCT
    x : INT;
    y : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mobj_t", '''// A monster, item, shot or other thing in the level
TYPE mobj_t :
STRUCT
    // List: thinker links.
    thinker : thinker_t;
    // Info for drawing: position.
    x : DINT;
    y : DINT;
    z : DINT;
    // More list: links in sector (if needed)
    snext : POINTER TO mobj_t;
    sprev : POINTER TO mobj_t;
    // More drawing info: to determine current sprite.
    angle : DWORD; // orientation
    sprite : DINT; // used to find patch_t and flip value
    frame : DINT; // might be ORed with FF_FULLBRIGHT
    // Interaction info, by BLOCKMAP.
    // Links in blocks (if needed).
    bnext : POINTER TO mobj_t;
    bprev : POINTER TO mobj_t;
    subsector : POINTER TO subsector_t;
    // The closest interval over all contacted Sectors.
    floorz : DINT;
    ceilingz : DINT;
    // For movement checking.
    radius : DINT;
    height : DINT;
    // Momentums, used to update position.
    momx : DINT;
    momy : DINT;
    momz : DINT;
    kind : DINT;
    info : POINTER TO mobjinfo_t; // &mobjinfo[mobj->type]
    tics : DINT; // state tic counter
    state : POINTER TO state_t;
    flags : DWORD;
    health : DINT;
    // Movement direction, movement generation (zig-zagging).
    movedir : DINT; // 0-7
    movecount : DINT; // when 0, select a new dir
    // Thing being chased/attacked (or NULL),
    // also the originator for missiles.
    target : POINTER TO mobj_t;
    // Reaction time: if non 0, don't attack yet.
    // Used by player to freeze a bit after teleporting.
    reactiontime : DINT;
    // If >0, the target will be chased
    // no matter what (even if shot)
    threshold : DINT;
    // Additional info record for player avatars only.
    // Only valid if type == MT_PLAYER
    player : POINTER TO player_t;
    // Player number last looked for.
    lastlook : DINT;
    // For nightmare respawn.
    spawnpoint : mapthing_t;
    // Thing being chased/attacked for tracers.
    tracer : POINTER TO mobj_t;
END_STRUCT
END_TYPE
''', None, None),
("dut", "mobjinfo_t", '''// What a kind of thing can do
TYPE mobjinfo_t :
STRUCT
    doomednum : DINT;
    spawnstate : DINT;
    spawnhealth : DINT;
    seestate : DINT;
    seesound : DINT;
    reactiontime : DINT;
    attacksound : DINT;
    painstate : DINT;
    painchance : DINT;
    painsound : DINT;
    meleestate : DINT;
    missilestate : DINT;
    deathstate : DINT;
    xdeathstate : DINT;
    deathsound : DINT;
    speed : DINT;
    radius : DINT;
    height : DINT;
    mass : DINT;
    damage : DINT;
    activesound : DINT;
    flags : DWORD;
    raisestate : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "node_t", '''// A split of the level in two halves
TYPE node_t :
STRUCT
    // Partition line.
    x : DINT;
    y : DINT;
    dx : DINT;
    dy : DINT;
    // Bounding box for each child.
    arBbox : ARRAY[0..1] OF ARRAY[0..3] OF DINT;
    // If NF_SUBSECTOR its a subsector.
    arChildren : ARRAY[0..1] OF WORD;
END_STRUCT
END_TYPE
''', None, None),
("dut", "plat_t", '''// A lift
TYPE plat_t :
STRUCT
    thinker : thinker_t;
    sector : POINTER TO sector_t;
    speed : DINT;
    low : DINT;
    high : DINT;
    wait : DINT;
    count : DINT;
    status : DINT;
    oldstatus : DINT;
    xCrush : BOOL;
    tag : DINT;
    kind : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "player_t", '''// The player
TYPE player_t :
STRUCT
    mo : POINTER TO mobj_t;
    playerstate : DINT;
    cmd : ticcmd_t;
    // Determine POV,
    // including viewpoint bobbing during movement.
    // Focal origin above r.z
    viewz : DINT;
    // Base height above floor for viewz.
    viewheight : DINT;
    // Bob/squat speed.
    deltaviewheight : DINT;
    // bounded/scaled total momentum.
    bob : DINT;
    // This is only used between levels,
    // mo->health is used during levels.
    health : DINT;
    armorpoints : DINT;
    // Armor type is 0-2.
    armortype : DINT;
    // Power ups. invinc and invis are tic counters.
    arPowers : ARRAY[0..5] OF DINT;
    arxCards : ARRAY[0..5] OF BOOL;
    xBackpack : BOOL;
    // Frags, kills of other players.
    arFrags : ARRAY[0..3] OF DINT;
    readyweapon : DINT;
    // Is WP_NOCHANGE if not changing.
    pendingweapon : DINT;
    arxWeaponowned : ARRAY[0..8] OF BOOL;
    arAmmo : ARRAY[0..3] OF DINT;
    arMaxammo : ARRAY[0..3] OF DINT;
    // True if button down last tic.
    attackdown : DINT;
    usedown : DINT;
    // Bit flags, for cheats and debug.
    // See cheat_t, above.
    cheats : DWORD;
    // Refired shots are less accurate.
    refire : DINT;
    // For intermission stats.
    killcount : DINT;
    itemcount : DINT;
    secretcount : DINT;
    // Hint messages.
    message : STRING(80);
    // For screen flashing (red or bright).
    damagecount : DINT;
    bonuscount : DINT;
    // Who did damage (NULL for floors/ceilings).
    attacker : POINTER TO mobj_t;
    // So gun flashes light up areas.
    extralight : DINT;
    // Current PLAYPAL, ???
    // can be set to REDCOLORMAP for pain, etc.
    fixedcolormap : DINT;
    // Player skin colorshift,
    // 0-3 for which color to draw player.
    colormap : DINT;
    // Overlay view sprites (gun, etc).
    arPsprites : ARRAY[0..1] OF pspdef_t;
    // True if secret level has been done.
    xDidsecret : BOOL;
    nIndex : DINT; // its own number
END_STRUCT
END_TYPE
''', None, None),
("dut", "pspdef_t", '''// The weapon in the hand
TYPE pspdef_t :
STRUCT
    state : POINTER TO state_t; // a NULL state means not active
    tics : DINT;
    sx : DINT;
    sy : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "sector_t", '''// A room: floor, ceiling and light
TYPE sector_t :
STRUCT
    floorheight : DINT;
    ceilingheight : DINT;
    floorpic : INT;
    ceilingpic : INT;
    lightlevel : INT;
    special : INT;
    tag : INT;
    // 0 = untraversed, 1,2 = sndlines -1
    soundtraversed : DINT;
    // thing that made a sound (or null)
    soundtarget : POINTER TO mobj_t;
    // mapblock bounding box for height changes
    arBlockbox : ARRAY[0..3] OF DINT;
    // origin for any sounds played by the sector
    soundorg : degenmobj_t;
    // if == validcount, already checked
    validcount : DINT;
    // list of mobjs in sector
    thinglist : POINTER TO mobj_t;
    // thinker_t for reversable actions
    specialdata : POINTER TO BYTE;
    linecount : DINT;
    lines : POINTER TO POINTER TO line_t; // [linecount] size
    nIndex : DINT; // its own number
END_STRUCT
END_TYPE
''', None, None),
("dut", "seg_t", '''// A piece of wall
TYPE seg_t :
STRUCT
    v1 : POINTER TO vertex_t;
    v2 : POINTER TO vertex_t;
    offset : DINT;
    angle : DWORD;
    sidedef : POINTER TO side_t;
    linedef : POINTER TO line_t;
    // Sector references.
    // Could be retrieved from linedef, too.
    // backsector is NULL for one sided lines
    frontsector : POINTER TO sector_t;
    backsector : POINTER TO sector_t;
END_STRUCT
END_TYPE
''', None, None),
("dut", "side_t", '''// One side of a wall
TYPE side_t :
STRUCT
    // add this to the calculated texture column
    textureoffset : DINT;
    // add this to the calculated texture top
    rowoffset : DINT;
    // Texture indices.
    // We do not maintain names here.
    toptexture : INT;
    bottomtexture : INT;
    midtexture : INT;
    // Sector the SideDef is facing.
    sector : POINTER TO sector_t;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomLink", '''// What the game logic and the picture need from each other.
// Only one of them works on it at a time, nState says which one.
TYPE ST_DoomLink :
STRUCT
    nState : DINT; // 0 = needs the WAD, 1 = busy with the start, 2 = waits for a clock step, 3 = needs a picture, 4 = stopped, 5 = did a game step, count along
    nTic : DINT; // the game clock, 35 per second
    nKeysIn : DINT; // key events written
    nKeysOut : DINT; // key events read
    nWadMax : DINT; // bytes of room behind pWad
    nWadSize : DINT;
    nLumps : DINT; // number of entries in the WAD directory
    nLumpTable : DINT; // where the directory starts in the WAD
    // ---- the 3D view
    nLevel : DINT; // counts the started levels
    nSectors : DINT;
    nSides : DINT;
    nLines : DINT;
    nThings : DINT;
    nViewX : DINT; // the player's eyes, 65536 = one map unit
    nViewY : DINT;
    nViewZ : DINT;
    dwViewAngle : DWORD;
    nExtraLight : DINT; // gun flash
    nFixedMap : DINT; // light goggles, invulnerability
    nViewLight : DINT; // light where the player stands
    nInvisible : DINT;
    nSkyFlat : DINT;
    nSkyTexture : DINT;
    nSideView : DINT; // 1 = no weapon
    nSprites : DINT;
    arWeapon : ARRAY[0..7] OF DINT; // twice: sprite (-1 = none), frame, x, y
    // ---- the game
    nMode : DINT; // 0 = shareware, 1 = registered, 2 = DOOM 2, 3 = Ultimate DOOM
    nVersion : DINT; // 6 and higher = Ultimate DOOM or Final DOOM
    nMission : DINT; // 0 = DOOM, 1 = DOOM 2, 2 = TNT, 3 = Plutonia
    nEpisode : DINT;
    nMap : DINT;
    nGameState : DINT; // 0 = level, 1 = score, 2 = end, 3 = title and demos
    nDemo : DINT; // 1 = title or demo: any key opens the menu
    nUserGame : DINT; // 1 = the player plays
    nPaused : DINT;
    nWipe : DINT; // 1 = melt to the new picture
    nGameTic : DINT;
    nMenuTics : DINT; // for the blinking skull
    // ---- the player
    nStarts : DINT; // counts every new start of the player
    nHealth : DINT;
    nArmor : DINT;
    nReadyAmmo : DINT; // which ammo the weapon needs, 0..3, more = none
    nDamage : DINT; // red screen
    nBonus : DINT; // yellow screen
    nGod : DINT;
    nFiring : DINT;
    nStrength : DINT;
    nSuit : DINT;
    nAllMap : DINT;
    nAttacked : DINT; // 1 = by something at nAttackerX, nAttackerY
    nAttackerX : DINT;
    nAttackerY : DINT;
    nX : DINT;
    nY : DINT;
    dwAngle : DWORD;
    arnAmmo : ARRAY[0..3] OF DINT;
    arnMaxAmmo : ARRAY[0..3] OF DINT;
    arnWeapons : ARRAY[0..8] OF DINT; // 1 = the player has it
    arnStartWeapons : ARRAY[0..8] OF DINT;
    arnCards : ARRAY[0..5] OF DINT;
    nNetGame : DINT; // 1 = a demo with more players
    // ---- the score of the level and the end of the game
    nScores : DINT; // counts the finished levels
    nPressed : DINT; // 1 = fire or use was pressed
    nScoreEpisode : DINT; // all from 0
    nLast : DINT;
    nNext : DINT;
    nSecretLevel : DINT; // 1 = was in the secret level
    nMaxKills : DINT;
    nMaxItems : DINT;
    nMaxSecrets : DINT;
    nKills : DINT;
    nItems : DINT;
    nSecrets : DINT;
    nTime : DINT; // seconds
    nPar : DINT;
    nEndStage : DINT; // 0 = story, 1 = picture, 2 = the monsters of DOOM 2
    nEndCount : DINT;
    nCastSprite : DINT;
    nCastFrame : DINT;
    // ---- the menu and the map change these, the game takes them over
    nBlocks : DINT; // screen size from the menu, 3..11
    nDetail : DINT; // 1 = low detail
    nMessages : DINT; // 1 = show them
    nGamma : DINT; // brightness, 0..4
    nSfxVolume : DINT;
    nMusicVolume : DINT;
    nMouse : DINT;
    nMenuActive : DINT;
    nMapActive : DINT;
    nViewActive : DINT;
    nRandom : DINT; // place in the table of random numbers
    nMessage : DINT; // 0 = none, 1 = the game has one in arText, 2 = the menu wrote one, 3 = the game knows it
    nCommand : DINT; // 1 = new game, 2 = load, 3 = save, 4 = end the game, 5 = quit, 6 = next level
    nArg1 : DINT; // skill or place of the saved game
    nArg2 : DINT; // episode
    arnSaveUsed : ARRAY[0..5] OF DINT;
    pWad : POINTER TO BYTE;
    pScreen : POINTER TO BYTE; // 320 x 200, the second part of arPicture
    pSectors : POINTER TO ST_DoomSector;
    pSides : POINTER TO ST_DoomSide;
    pThings : POINTER TO ST_DoomThing;
    pLineInfo : POINTER TO BYTE; // per line: 1 = seen, for the automap, 2 = teleporter
    pTextureNow : POINTER TO DINT; // animated walls: which picture now
    pFlatNow : POINTER TO DINT; // the same for floors
    pSpriteNames : POINTER TO BYTE; // 4 letters each
    pSine : POINTER TO DINT; // DOOM's own tables
    pTangent : POINTER TO DINT;
    pArcTan : POINTER TO DWORD;
    pGamma : POINTER TO BYTE; // 5 x 256
    pRandom : POINTER TO BYTE; // 256
    pEndText : POINTER TO BYTE;
    arPicture : ARRAY[0..64767] OF BYTE; // 256 colors of 3 bytes, then 320 x 200
    arMapName : ARRAY[0..7] OF BYTE;
    arPage : ARRAY[0..7] OF BYTE; // title or credits
    arEndFlat : ARRAY[0..7] OF BYTE;
    arTitle : ARRAY[0..63] OF BYTE; // of the level
    arText : ARRAY[0..87] OF BYTE; // message
    arSaveNames : ARRAY[0..143] OF BYTE; // 6 x 24
    arWadName : ARRAY[0..79] OF BYTE;
    arKeyCode : ARRAY[0..31] OF BYTE;
    arKeyDown : ARRAY[0..31] OF BYTE; // 0 = up, 1 = down, 2 = down, but only for cheats
    arKeyTyped : ARRAY[0..31] OF BYTE; // the letter
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomVoice", '''// One of the 8 sounds at the same time. The page has the sounds itself, this says what to do
TYPE ST_DoomVoice :
STRUCT
    bySound : BYTE; // number of the sound, 0 = stop
    byLeft : BYTE; // volume
    byRight : BYTE;
    byNo : BYTE; // changes with every start and stop
END_STRUCT
END_TYPE
''', None, None),
("enum", "E_SoundCard", '''{attribute 'qualified_only'}
{attribute 'strict'}
// The music cards. For a new one: add it here, on the web page, and at every place with E_SoundCard.OPL2
TYPE E_SoundCard :
(
    OFF := 0, // no music, and no work for the PLC
    OPL2 := 1, // AdLib and Sound Blaster, with the Yamaha YM3812
    WAVETABLE := 2 // like the AWE32. Needs TimGM6mb.sf2 next to doom1.wad
) DINT;
END_TYPE
''', None, None),
("dut", "ST_OplOperator", '''// One of the 18 operators (tone generators) of the Yamaha chip
TYPE ST_OplOperator :
STRUCT
    // Settings, from the registers
    xTremolo : BOOL;
    xVibrato : BOOL;
    xHold : BOOL; // stay at the sustain level as long as the key is down
    xFastHigh : BOOL; // high notes fade faster
    nMultiply : DINT;
    nHighSofter : DINT; // how much softer high notes are, 0..3
    nSofter : DINT; // 0 = loudest, 63 = softest
    nAttack : DINT;
    nDecay : DINT;
    nSustain : DINT;
    nRelease : DINT;
    nWave : DINT; // 0 = sine, 1 = half sine, 2 = positive sine, 3 = quarter sine
    // State
    nStage : DINT; // 0 = attack, 1 = decay, 2 = sustain, 3 = release
    nFade : DINT; // 0 = loud, 511 = silent
    dwPhase : DWORD;
    nOut : DINT;
    nOutBefore : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_OplChannel", '''// One of the 9 channels of the Yamaha chip: two operators that make one tone
TYPE ST_OplChannel :
STRUCT
    xKey : BOOL; // the key is down
    nFrequency : DINT;
    nOctave : DINT;
    nFeedback : DINT;
    xAdd : BOOL; // TRUE = add the two operators, FALSE = the first one bends the second
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_OplVoice", '''// What one of the 9 channels of the Yamaha chip is playing
TYPE ST_OplVoice :
STRUCT
    nTrack : DINT; // the track of the song, -1 = none
    nKey : DINT; // the key that was pressed
    nNote : DINT; // the note that sounds
    nLoudness : DINT; // how hard the key was pressed
    nInstrument : DINT; // -1 = none yet
    nPart : DINT; // some instruments use two voices: 0 = the first, 1 = the second
    nTone : DINT; // frequency and octave, as in the registers
    nVolume1 : DINT; // the volume registers of the two operators
    nVolume2 : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_OplTrack", '''// One of the 16 tracks of a song
TYPE ST_OplTrack :
STRUCT
    nInstrument : DINT; // 0..127
    nWanted : DINT; // the volume the song asks for, 0..127
    nVolume : DINT; // the same, but not louder than the menu allows
    nBend : DINT; // pitch wheel, -64..63
    nLoudness : DINT; // of the last key
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomPicture", '''// One picture, sent to the browser exactly as it lies in memory
TYPE ST_DoomPicture :
STRUCT
    Magic : UDINT; // always 16#4D4F4F44 = 'DOOM'
    PictureNo : UDINT;
    arData : ARRAY[0..64767] OF BYTE; // 256 colors of 3 bytes, then 320 x 200
    arVoices : ARRAY[0..7] OF ST_DoomVoice; // the sounds of this moment
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomPacket", '''// A picture and the music since the picture before, sent as they lie in memory
TYPE ST_DoomPacket :
STRUCT
    stPicture : ST_DoomPicture;
    nCard : DINT; // the music card, see E_SoundCard
    nSoundFont : DINT; // 1 = the wavetable card can be chosen
    nSoundEffects : DINT; // 1 = on
    nMusic : DINT; // number of samples that follow
    ariMusic : ARRAY[0..16383] OF INT; // twice as many in stereo
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomPlayer", '''// One browser connection
TYPE ST_DoomPlayer :
STRUCT
    xUsed : BOOL;
    hSocket : POINTER TO BYTE;
    nState : DINT; // 0 = read request, 1 = send text, 2 = send pictures, 3 = send sounds
    nAfter : DINT; // 0 = read again, 1 = close, 2 = send pictures, 3 = send sounds
    arRequest : ARRAY[0..79] OF BYTE;
    nRequest : DINT;
    nEndMarks : DINT;
    nPos : DINT;
    nEnd : DINT;
    nSound : DINT; // which sound is on its way
    arSoundHead : ARRAY[0..1] OF DINT; // its number and its size, sent before it
    tLast : LTIME; // last time something moved
    udiMusic : UDINT; // music samples up to this number are sent
    stPacket : ST_DoomPacket;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomSector", '''// A room of the level as it is now
TYPE ST_DoomSector :
STRUCT
    nFloor : DINT;
    nCeiling : DINT;
    nFloorPic : DINT;
    nCeilingPic : DINT;
    nLight : DINT;
    nFirstThing : DINT;
    nThings : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomSide", '''// One side of a wall as it is now
TYPE ST_DoomSide :
STRUCT
    nOffsetX : DINT;
    nOffsetY : DINT;
    nTop : DINT; // textures, 0 = none
    nBottom : DINT;
    nMiddle : DINT;
    nSector : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomThing", '''// A monster, item or other object
TYPE ST_DoomThing :
STRUCT
    nX : DINT;
    nY : DINT;
    nZ : DINT;
    dwAngle : DWORD;
    nSprite : DINT;
    dwFrame : DWORD;
    dwFlags : DWORD;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomVisible", '''// A sprite on the screen
TYPE ST_DoomVisible :
STRUCT
    nX1 : DINT;
    nX2 : DINT;
    nX : DINT; // place in the level
    nY : DINT;
    nZ : DINT;
    nZTop : DINT;
    nStart : DINT;
    nScale : DINT;
    nStep : DINT; // below 0 = mirrored
    nMiddle : DINT;
    nPatch : DINT; // position in the WAD
    nMap : DINT; // light table, -1 = shadow monster
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_DoomWall", '''// A wall piece that was drawn; it can hide sprites behind it
TYPE ST_DoomWall :
STRUCT
    nSeg : DINT;
    nX1 : DINT;
    nX2 : DINT;
    nScale1 : DINT;
    nScale2 : DINT;
    nScaleStep : DINT;
    xHidesLow : BOOL;
    xHidesHigh : BOOL;
    nLowHeight : DINT;
    nHighHeight : DINT;
    nTopClip : DINT; // position in ariClip for x = 0, -1 = none
    nBottomClip : DINT;
    nMasked : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_MapLine", '''// A wall line, exactly as in the WAD
TYPE ST_MapLine :
STRUCT
    wVertex1 : WORD;
    wVertex2 : WORD;
    wFlags : WORD; // 4 = two sides, 8 = top fixed, 16 = bottom fixed
    iSpecial : INT;
    iTag : INT;
    arSide : ARRAY[0..1] OF WORD;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_MapNode", '''// A split of the level in two halves, exactly as in the WAD
TYPE ST_MapNode :
STRUCT
    iX : INT;
    iY : INT;
    iDx : INT;
    iDy : INT;
    arBox : ARRAY[0..7] OF INT; // twice: top, bottom, left, right
    arChild : ARRAY[0..1] OF WORD; // 16#8000 = subsector
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_MapSeg", '''// A piece of wall, exactly as in the WAD
TYPE ST_MapSeg :
STRUCT
    wVertex1 : WORD;
    wVertex2 : WORD;
    wAngle : WORD;
    wLine : WORD;
    wSide : WORD;
    iOffset : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "state_t", '''// One picture of an animation and what happens then
TYPE state_t :
STRUCT
    sprite : DINT;
    frame : DINT;
    tics : DINT;
    // void (*action) ();
    act : DINT;
    nextstate : DINT;
    misc1 : DINT;
    misc2 : DINT;
    nIndex : DINT; // its own number
END_STRUCT
END_TYPE
''', None, None),
("dut", "strobe_t", '''// A blinking light
TYPE strobe_t :
STRUCT
    thinker : thinker_t;
    sector : POINTER TO sector_t;
    count : DINT;
    minlight : DINT;
    maxlight : DINT;
    darktime : DINT;
    brighttime : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "subsector_t", '''// A corner of a room without bends
TYPE subsector_t :
STRUCT
    sector : POINTER TO sector_t;
    numlines : INT;
    firstline : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "switchlist_t", '''// The two pictures of a switch
TYPE switchlist_t :
STRUCT
    name1 : STRING(80);
    name2 : STRING(80);
    episode : INT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "textscreen_t", '''// When a story is shown
TYPE textscreen_t :
STRUCT
    mission : DINT;
    episode : DINT;
    level : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "thinker_t", '''// Everything that moves by itself starts with this
TYPE thinker_t :
STRUCT
    prev : POINTER TO thinker_t;
    next : POINTER TO thinker_t;
    func : DINT; // which function moves it, see FB_DoomActions. -1 = remove it
    pWaiting : POINTER TO thinker_t; // for FB_DoomMemory: the next one that is gone
    nSize : DINT; // in bytes
END_STRUCT
END_TYPE
''', None, None),
("dut", "ticcmd_t", '''// What a player does in one step
TYPE ticcmd_t :
STRUCT
    forwardmove : SINT; // 2048 for move
    sidemove : SINT; // 2048 for move
    angleturn : INT; // <<16 for angle delta
    buttons : DWORD;
END_STRUCT
END_TYPE
''', None, None),
("dut", "vertex_t", '''// A point on the map
TYPE vertex_t :
STRUCT
    x : DINT;
    y : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "vldoor_t", '''// A door
TYPE vldoor_t :
STRUCT
    thinker : thinker_t;
    kind : DINT;
    sector : POINTER TO sector_t;
    topheight : DINT;
    speed : DINT;
    // 1 = up, 0 = waiting at top, -1 = down
    direction : DINT;
    // tics to wait at the top
    topwait : DINT;
    // (keep in case a door going down is reset)
    // when it reaches 0, start going down
    topcountdown : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "wbplayerstruct_t", '''// The score of one player
TYPE wbplayerstruct_t :
STRUCT
    xIn : BOOL; // whether the player is in game
    // Player stats, kills, collected items etc.
    skills : DINT;
    sitems : DINT;
    ssecret : DINT;
    stime : DINT;
    arFrags : ARRAY[0..3] OF DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "wbstartstruct_t", '''// The score of a finished level
TYPE wbstartstruct_t :
STRUCT
    epsd : DINT; // episode # (0-2)
    // if true, splash the secret level
    xDidsecret : BOOL;
    // previous and next levels, origin 0
    last : DINT;
    next : DINT;
    maxkills : DINT;
    maxitems : DINT;
    maxsecret : DINT;
    // the par time
    partime : DINT;
    // index of this player in game
    pnum : DINT;
    arPlyr : ARRAY[0..3] OF wbplayerstruct_t;
END_STRUCT
END_TYPE
''', None, None),
("dut", "channel_t", '''// A sound that is playing
TYPE channel_t :
STRUCT
    sfx : DINT; // number of the sound, 0 = channel is free
    // origin of sound, 0 = the player or the menu
    origin : POINTER TO degenmobj_t;
    liEnd : LINT; // when it is over, by the clock in nanoseconds
    nNo : DINT; // counts the starts and stops
END_STRUCT
END_TYPE
''', None, None),
("dut", "weaponinfo_t", '''// What a weapon needs and how it moves
TYPE weaponinfo_t :
STRUCT
    ammo : DINT;
    upstate : DINT;
    downstate : DINT;
    readystate : DINT;
    atkstate : DINT;
    flashstate : DINT;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_WaveVoice", '''// One of the 32 voices of the wavetable card. Times are in samples, 1.0 = full volume
TYPE ST_WaveVoice :
STRUCT
    nTrack : DINT; // -1 = free
    nKey : DINT;
    nGroup : DINT; // a new note stops the others of its group, like a closed hi-hat. 0 = none
    udiNo : UDINT; // counts the notes, to find the oldest
    xReleased : BOOL;
    xHeld : BOOL; // released, but the pedal is down
    // The recording
    nPos : DINT;
    dwRest : DWORD; // behind the point, 65536 = one sample
    nEnd : DINT;
    nLoopStart : DINT;
    nLoopEnd : DINT;
    nLoop : DINT; // 0 = no, 1 = always, 3 = until the key goes up
    rCents : REAL; // pitch without what moves it, 100 = one note
    rRatio : REAL; // speed of the recording at 0 cents
    rLastCents : REAL; // for dwStep
    dwStep : DWORD;
    // The volume and what moves it
    rLoudness : REAL; // attenuation in 1/10 dB, without the volume of the track
    rPan : REAL; // -500 = left, 500 = right
    rPanTrack : REAL; // how much of the pan of the track is added
    rLeft : REAL;
    rRight : REAL;
    rVolume : REAL; // now
    nStage : DINT; // 0 = delay, 1 = attack, 2 = hold, 3 = decay, 4 = release
    rLevel : REAL;
    nTimer : DINT; // samples left in this stage
    rAttack : REAL; // change per sample
    nHold : DINT;
    rDecay : REAL;
    rSustain : REAL;
    rRelease : REAL;
    // The second envelope, for pitch and filter
    nStage2 : DINT;
    rLevel2 : REAL;
    nTimer2 : DINT;
    rAttack2 : REAL;
    nHold2 : DINT;
    rDecay2 : REAL;
    rSustain2 : REAL;
    rRelease2 : REAL;
    rPitch2 : REAL; // in cents
    rFilter2 : REAL;
    // Two slow waves: the first moves pitch, filter and volume, the second the pitch
    nWaitA : DINT;
    rWaveA : REAL; // 0..4, one round
    rStepA : REAL;
    rPitchA : REAL;
    rFilterA : REAL;
    rVolumeA : REAL;
    nWaitB : DINT;
    rWaveB : REAL;
    rStepB : REAL;
    rPitchB : REAL;
    rTrembleA : REAL; // how much of the modulation of the track goes to them
    rTrembleB : REAL;
    // The filter
    xFilter : BOOL;
    rCutoff : REAL; // in cents
    rLastCutoff : REAL;
    rSharp : REAL;
    rGain : REAL;
    rA1 : REAL;
    rA2 : REAL;
    rB1 : REAL;
    rOld1 : REAL;
    rOld2 : REAL;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_WaveTrack", '''// One of the 16 tracks of a song
TYPE ST_WaveTrack :
STRUCT
    nInstrument : DINT; // 0..127
    nVolume : DINT; // 0..127
    nExpression : DINT; // 0..127, a second volume
    nPan : DINT; // 0 = left, 64 = middle, 127 = right
    nBend : DINT; // -128..127, 64 = one note
    nTremble : DINT; // modulation, 0..127
    nLoudness : DINT; // of the last key
    xPedal : BOOL;
END_STRUCT
END_TYPE
''', None, None),
("dut", "ST_SoundFont", '''// A file with recorded instruments, in memory. FB_DoomWaveFile fills this
TYPE ST_SoundFont :
STRUCT
    xReady : BOOL;
    pFile : POINTER TO BYTE;
    nSamples : DINT; // where the parts are in the file
    nPresetBags : DINT;
    nPresetSettings : DINT;
    nInstruments : DINT;
    nInstrumentBags : DINT;
    nInstrumentSettings : DINT;
    nInstrumentLinks : DINT;
    nHeaders : DINT;
    arnPresets : ARRAY[0..128] OF DINT; // where the 128 instruments are, 128 = the drums. -1 = not there
END_STRUCT
END_TYPE
''', None, None),
("gvl", "GVL_Doom", '''{attribute 'qualified_only'}
// The state of the game. The names are those of id Software
VAR_GLOBAL
    stLink : ST_DoomLink; // what the game and the display tell each other
    sError : STRING(80); // not empty: the game stopped, and this is why
    pMemory : POINTER TO BYTE; // the memory for the level
    nMemorySize : DINT;
    pSaveRoom : POINTER TO BYTE; // room for one saved game
    nSaveRoom : DINT; // in bytes
    sFolder : STRING(80); // where the WAD is: the saved games go there too
    pTaken : POINTER TO BYTE; // the last piece that was taken from it
    arEndText : ARRAY[0..1023] OF BYTE; // the story at the end, or the name of a monster
    // ---- the parts of the game
    fbEngine : FB_DoomEngine;
    fbFiles : FB_DoomFiles;
    fbMemory : FB_DoomMemory;
    fbSaves : FB_DoomSaves;
    fbDice : FB_DoomDice;
    fbActions : FB_DoomActions;
    fbThings : FB_DoomThings;
    fbEnemies : FB_DoomEnemies;
    fbMoves : FB_DoomMoves;
    fbGeometry : FB_DoomGeometry;
    fbSight : FB_DoomSight;
    fbDamage : FB_DoomDamage;
    fbWeapons : FB_DoomWeapons;
    fbWalk : FB_DoomWalk;
    fbSpecials : FB_DoomSpecials;
    fbDoors : FB_DoomDoors;
    fbFloors : FB_DoomFloors;
    fbLifts : FB_DoomLifts;
    fbCeilings : FB_DoomCeilings;
    fbLights : FB_DoomLights;
    fbSwitches : FB_DoomSwitches;
    fbTeleports : FB_DoomTeleports;
    fbThinkers : FB_DoomThinkers;
    fbGame : FB_DoomGame;
    fbLevel : FB_DoomLevel;
    fbFinale : FB_DoomFinale;
    fbCheats : FB_DoomCheats;
    fbTitle : FB_DoomTitle;
    fbSounds : FB_DoomSounds;
    // ---- Things: monsters, items, shots and the players on the map
    arItemrespawnque : ARRAY[0..127] OF mapthing_t;
    arItemrespawntime : ARRAY[0..127] OF DINT;
    iquehead : DINT;
    iquetail : DINT;
    dummy_mobj : mobj_t; // stands still at 0, 0
    // ---- What the monsters do
    arOpposite : ARRAY[0..8] OF DINT := [4, 5, 6, 7, 0, 1, 2, 3, 8];
    arDiags : ARRAY[0..3] OF DINT := [3, 1, 5, 7];
    soundtarget : POINTER TO mobj_t;
    arXspeed : ARRAY[0..7] OF DINT := [65536, 47000, 0, -47000, -65536, -47000, 0, 47000];
    arYspeed : ARRAY[0..7] OF DINT := [0, 47000, 65536, 47000, 0, -47000, -65536, -47000];
    TRACEANGLE : DINT := 201326592;
    corpsehit : POINTER TO mobj_t;
    vileobj : POINTER TO mobj_t;
    viletryx : DINT;
    viletryy : DINT;
    arBraintargets : ARRAY[0..31] OF POINTER TO mobj_t;
    numbraintargets : DINT;
    braintargeton : DINT;
    arSoundlist : ARRAY[0..4095] OF POINTER TO sector_t;
    arSoundlevel : ARRAY[0..4095] OF DINT;
    // ---- Moving, sliding along walls, shooting and using
    arTmbbox : ARRAY[0..3] OF DINT;
    tmthing : POINTER TO mobj_t;
    tmflags : DWORD;
    tmx : DINT;
    tmy : DINT;
    xFloatok : BOOL;
    tmfloorz : DINT;
    tmceilingz : DINT;
    tmdropoffz : DINT;
    ceilingline : POINTER TO line_t;
    arSpechit : ARRAY[0..19] OF POINTER TO line_t;
    numspechit : DINT;
    bestslidefrac : DINT;
    secondslidefrac : DINT;
    bestslideline : POINTER TO line_t;
    secondslideline : POINTER TO line_t;
    slidemo : POINTER TO mobj_t;
    tmxmove : DINT;
    tmymove : DINT;
    linetarget : POINTER TO mobj_t; // who got hit (or NULL)
    shootthing : POINTER TO mobj_t;
    shootz : DINT;
    la_damage : DINT;
    attackrange : DINT;
    aimslope : DINT;
    usething : POINTER TO mobj_t;
    bombsource : POINTER TO mobj_t;
    bombspot : POINTER TO mobj_t;
    bombdamage : DINT;
    xCrushchange : BOOL;
    xNofit : BOOL;
    // ---- Lines, sides, distances and what is in a block of the map
    opentop : DINT;
    openbottom : DINT;
    openrange : DINT;
    lowfloor : DINT;
    arIntercepts : ARRAY[0..188] OF intercept_t;
    trace : divline_t;
    xEarlyout : BOOL;
    // ---- Can one thing see another?
    sightzstart : DINT; // eye z of looker
    topslope : DINT;
    bottomslope : DINT; // slopes to top and bottom of target
    strace : divline_t; // from t1 to t2
    t2x : DINT;
    t2y : DINT;
    arSightcounts : ARRAY[0..1] OF DINT;
    // ---- Damage, kills and picking up items
    arMaxammo : ARRAY[0..3] OF DINT := [200, 50, 300, 50];
    arClipammo : ARRAY[0..3] OF DINT := [10, 4, 20, 1];
    // ---- The weapons of the player
    bulletslope : DINT;
    // ---- How the player walks, falls and dies
    xOnground : BOOL;
    // ---- Special lines and rooms, moving wall pictures
    arAnims : ARRAY[0..31] OF anim_t;
    xLevelTimer : BOOL;
    levelTimeCount : DINT;
    numlinespecials : INT;
    arLinespeciallist : ARRAY[0..63] OF POINTER TO line_t;
    // ---- Lifts
    arActiveplats : ARRAY[0..29] OF POINTER TO plat_t;
    // ---- Moving ceilings
    arFinesine : ARRAY[0..10239] OF DINT;
    arFinetangent : ARRAY[0..4095] OF DINT;
    arFlattranslation : ARRAY[0..8191] OF DINT;
    gamemode : DINT;
    gametic : DINT;
    gameversion : DINT;
    arNetcmds : ARRAY[0..3] OF ticcmd_t;
    numanims : DINT;
    skyflatnum : DINT;
    arTextureheight : ARRAY[0..8191] OF DINT;
    arTexturetranslation : ARRAY[0..8191] OF DINT;
    arWeaponinfo : ARRAY[0..8] OF weaponinfo_t;
    arActiveceilings : ARRAY[0..29] OF POINTER TO ceiling_t;
    // ---- Switches and buttons
    arAlphSwitchList : ARRAY[0..40] OF switchlist_t := [(name1 := 'SW1BRCOM', name2 := 'SW2BRCOM', episode := 1),
        (name1 := 'SW1BRN1', name2 := 'SW2BRN1', episode := 1),
        (name1 := 'SW1BRN2', name2 := 'SW2BRN2', episode := 1),
        (name1 := 'SW1BRNGN', name2 := 'SW2BRNGN', episode := 1),
        (name1 := 'SW1BROWN', name2 := 'SW2BROWN', episode := 1),
        (name1 := 'SW1COMM', name2 := 'SW2COMM', episode := 1),
        (name1 := 'SW1COMP', name2 := 'SW2COMP', episode := 1),
        (name1 := 'SW1DIRT', name2 := 'SW2DIRT', episode := 1),
        (name1 := 'SW1EXIT', name2 := 'SW2EXIT', episode := 1),
        (name1 := 'SW1GRAY', name2 := 'SW2GRAY', episode := 1),
        (name1 := 'SW1GRAY1', name2 := 'SW2GRAY1', episode := 1),
        (name1 := 'SW1METAL', name2 := 'SW2METAL', episode := 1),
        (name1 := 'SW1PIPE', name2 := 'SW2PIPE', episode := 1),
        (name1 := 'SW1SLAD', name2 := 'SW2SLAD', episode := 1),
        (name1 := 'SW1STARG', name2 := 'SW2STARG', episode := 1),
        (name1 := 'SW1STON1', name2 := 'SW2STON1', episode := 1),
        (name1 := 'SW1STON2', name2 := 'SW2STON2', episode := 1),
        (name1 := 'SW1STONE', name2 := 'SW2STONE', episode := 1),
        (name1 := 'SW1STRTN', name2 := 'SW2STRTN', episode := 1),
        (name1 := 'SW1BLUE', name2 := 'SW2BLUE', episode := 2),
        (name1 := 'SW1CMT', name2 := 'SW2CMT', episode := 2),
        (name1 := 'SW1GARG', name2 := 'SW2GARG', episode := 2),
        (name1 := 'SW1GSTON', name2 := 'SW2GSTON', episode := 2),
        (name1 := 'SW1HOT', name2 := 'SW2HOT', episode := 2),
        (name1 := 'SW1LION', name2 := 'SW2LION', episode := 2),
        (name1 := 'SW1SATYR', name2 := 'SW2SATYR', episode := 2),
        (name1 := 'SW1SKIN', name2 := 'SW2SKIN', episode := 2),
        (name1 := 'SW1VINE', name2 := 'SW2VINE', episode := 2),
        (name1 := 'SW1WOOD', name2 := 'SW2WOOD', episode := 2),
        (name1 := 'SW1PANEL', name2 := 'SW2PANEL', episode := 3),
        (name1 := 'SW1ROCK', name2 := 'SW2ROCK', episode := 3),
        (name1 := 'SW1MET2', name2 := 'SW2MET2', episode := 3),
        (name1 := 'SW1WDMET', name2 := 'SW2WDMET', episode := 3),
        (name1 := 'SW1BRIK', name2 := 'SW2BRIK', episode := 3),
        (name1 := 'SW1MOD1', name2 := 'SW2MOD1', episode := 3),
        (name1 := 'SW1ZIM', name2 := 'SW2ZIM', episode := 3),
        (name1 := 'SW1STON6', name2 := 'SW2STON6', episode := 3),
        (name1 := 'SW1TEK', name2 := 'SW2TEK', episode := 3),
        (name1 := 'SW1MARB', name2 := 'SW2MARB', episode := 3),
        (name1 := 'SW1SKULL', name2 := 'SW2SKULL', episode := 3),
        (name1 := '', name2 := '', episode := 0)];
    arSwitchlist : ARRAY[0..99] OF DINT;
    numswitches : DINT;
    arButtonlist : ARRAY[0..15] OF button_t;
    arButtonorg : ARRAY[0..15] OF degenmobj_t; // all 0, see P_UpdateSpecials
    // ---- Everything that moves by itself, once per step
    leveltime : DINT;
    thinkercap : thinker_t;
    // ---- The state of the game, new levels, players and demos
    skytexture : DINT;
    gameaction : DINT;
    gamestate : DINT;
    gameskill : DINT;
    xRespawnmonsters : BOOL;
    gameepisode : DINT;
    gamemap : DINT;
    timelimit : DINT;
    xPaused : BOOL;
    xSendpause : BOOL; // send a pause event next tic
    xSendsave : BOOL; // send a save event next tic
    xUsergame : BOOL; // ok to save / end game
    deathmatch : DINT; // only if started as net death
    xNetgame : BOOL; // only true if packets are broadcast
    arxPlayeringame : ARRAY[0..3] OF BOOL;
    arPlayers : ARRAY[0..3] OF player_t;
    arxTurbodetected : ARRAY[0..3] OF BOOL;
    consoleplayer : DINT; // player taking events and displaying
    displayplayer : DINT; // view being displayed
    levelstarttic : DINT; // gametic at level start
    totalitems : DINT; // for intermission
    totalkills : DINT; // for intermission
    totalsecret : DINT; // for intermission
    xLongtics : BOOL; // cph's doom 1.91 longtics hack
    xDemoplayback : BOOL;
    xNetdemo : BOOL;
    demo_p : POINTER TO BYTE;
    wminfo : wbstartstruct_t; // parms for world map / intermission
    arForwardmove : ARRAY[0..1] OF DINT := [25, 50];
    arSidemove : ARRAY[0..1] OF DINT := [24, 40];
    arAngleturn : ARRAY[0..2] OF DINT := [640, 1280, 320]; // + slow turn
    arxGamekeydown : ARRAY[0..255] OF BOOL;
    turnheld : DINT; // for accelerative turning
    savegameslot : DINT;
    arBodyque : ARRAY[0..31] OF POINTER TO mobj_t;
    bodyqueslot : DINT;
    arPars : ARRAY[0..39] OF DINT := [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 30, 75, 120, 90, 165,
        180, 180, 30, 165, 0, 90, 90, 90, 120, 90, 360, 240, 30, 170, 0, 90,
        45, 90, 150, 90, 90, 165, 30, 135];
    arCpars : ARRAY[0..31] OF DINT := [30, 90, 120, 120, 90, 150, 120, 120, 270, 90, 210, 150, 150, 150, 210, 150,
        420, 150, 210, 150, 240, 150, 180, 150, 150, 300, 330, 420, 300, 180, 120, 30];
    xSecretexit : BOOL;
    d_skill : DINT;
    d_episode : DINT;
    d_map : DINT;
    defdemoname : STRING(80);
    // ---- Starts a level: reads it from the WAD
    numvertexes : DINT;
    vertexes : POINTER TO vertex_t;
    numsegs : DINT;
    segs : POINTER TO seg_t;
    numsectors : DINT;
    sectors : POINTER TO sector_t;
    numsubsectors : DINT;
    subsectors : POINTER TO subsector_t;
    numnodes : DINT;
    nodes : POINTER TO node_t;
    numlines : DINT;
    lines : POINTER TO line_t;
    numsides : DINT;
    sides : POINTER TO side_t;
    totallines : DINT;
    bmapwidth : DINT;
    bmapheight : DINT; // size in mapblocks
    blockmap : POINTER TO INT; // int for larger maps
    blockmaplump : POINTER TO INT;
    bmaporgx : DINT;
    bmaporgy : DINT;
    blocklinks : POINTER TO POINTER TO mobj_t;
    rejectmatrix : POINTER TO BYTE;
    arDeathmatchstarts : ARRAY[0..9] OF mapthing_t;
    arPlayerstarts : ARRAY[0..3] OF mapthing_t;
    // ---- The end of an episode
    finalestage : DINT;
    finalecount : DWORD;
    arTextscreens : ARRAY[0..21] OF textscreen_t := [(mission := 0, episode := 1, level := 8),
        (mission := 0, episode := 2, level := 8),
        (mission := 0, episode := 3, level := 8),
        (mission := 0, episode := 4, level := 8),
        (mission := 1, episode := 1, level := 6),
        (mission := 1, episode := 1, level := 11),
        (mission := 1, episode := 1, level := 20),
        (mission := 1, episode := 1, level := 30),
        (mission := 1, episode := 1, level := 15),
        (mission := 1, episode := 1, level := 31),
        (mission := 2, episode := 1, level := 6),
        (mission := 2, episode := 1, level := 11),
        (mission := 2, episode := 1, level := 20),
        (mission := 2, episode := 1, level := 30),
        (mission := 2, episode := 1, level := 15),
        (mission := 2, episode := 1, level := 31),
        (mission := 3, episode := 1, level := 6),
        (mission := 3, episode := 1, level := 11),
        (mission := 3, episode := 1, level := 20),
        (mission := 3, episode := 1, level := 30),
        (mission := 3, episode := 1, level := 15),
        (mission := 3, episode := 1, level := 31)];
    castnum : DINT;
    casttics : DINT;
    caststate : POINTER TO state_t;
    xCastdeath : BOOL;
    castframes : DINT;
    castonmelee : DINT;
    xCastattacking : BOOL;
    // ---- The title and the demos
    xNomonsters : BOOL; // checkparm of -nomonsters
    xRespawnparm : BOOL; // checkparm of -respawn
    xFastparm : BOOL; // checkparm of -fast
    xAdvancedemo : BOOL;
    wipegamestate : DINT := 3;
    demosequence : DINT;
    pagetic : DINT;
    pagename : STRING(80);
    // ---- other
    finalelength : DINT;
    logical_gamemission : DINT;
    arMobjinfo : ARRAY[0..136] OF mobjinfo_t;
    numdeathmatchstarts : DINT;
    numintercepts : DINT;
    scorepressed : DINT;
    arStates : ARRAY[0..966] OF state_t;
    statusplayer : DINT;
    validcount : DINT := 1;
    arCasttype : ARRAY[0..16] OF DINT := [1, 2, 10, 11, 12, 18, 14, 17, 15, 20, 22, 5, 8, 3, 19, 21, 0];
    arAnimend : ARRAY[0..21] OF STRING(80) := ['NUKAGE3',
        'FWATER4',
        'SWATER4',
        'LAVA4',
        'BLOOD3',
        'RROCK08',
        'SLIME04',
        'SLIME08',
        'SLIME12',
        'BLODGR4',
        'SLADRIP3',
        'BLODRIP4',
        'FIREWALL',
        'GSTFONT3',
        'FIRELAVA',
        'FIREMAG3',
        'FIREBLU2',
        'ROCKRED3',
        'BFALL4',
        'SFALL4',
        'WFALL4',
        'DBRAIN4'];
    arAnimstart : ARRAY[0..21] OF STRING(80) := ['NUKAGE1',
        'FWATER1',
        'SWATER1',
        'LAVA1',
        'BLOOD1',
        'RROCK05',
        'SLIME01',
        'SLIME05',
        'SLIME09',
        'BLODGR1',
        'SLADRIP1',
        'BLODRIP1',
        'FIREWALA',
        'GSTFONT1',
        'FIRELAV3',
        'FIREMAG1',
        'FIREBLU1',
        'ROCKRED1',
        'BFALL1',
        'SFALL1',
        'WFALL1',
        'DBRAIN1'];
END_VAR
''', None, None),
("gvl", "GVL_DoomC", '''{attribute 'qualified_only'}
// The numbers of DOOM, with the names of id Software
VAR_GLOBAL CONSTANT
    FINEANGLES : DINT := 8192;
    FINEMASK : DINT := 8191;
    ANGLETOFINESHIFT : DINT := 19;
    ANG45 : DWORD := 16#20000000;
    ANG90 : DWORD := 16#40000000;
    ANG180 : DWORD := 16#80000000;
    ANG270 : DWORD := 16#C0000000;
    TICRATE : DINT := 35;
    DOOM_191_VERSION : DINT := 111;
    MAXPLAYERS : DINT := 4;
    MTF_AMBUSH : DWORD := 16#8;
    FRACBITS : DINT := 16;
    FRACUNIT : DINT := 65536;
    ML_BLOCKING : DWORD := 16#1;
    ML_BLOCKMONSTERS : DWORD := 16#2;
    ML_TWOSIDED : DWORD := 16#4;
    ML_SECRET : DWORD := 16#20;
    ML_SOUNDBLOCK : DWORD := 16#40;
    ML_MAPPED : DWORD := 16#100;
    NF_SUBSECTOR : DINT := 32768;
    GLOWSPEED : DINT := 8;
    STROBEBRIGHT : DINT := 5;
    FASTDARK : DINT := 15;
    SLOWDARK : DINT := 35;
    MAXSWITCHES : DINT := 50;
    MAXBUTTONS : DINT := 16;
    BUTTONTIME : DINT := 35;
    PLATWAIT : DINT := 3;
    PLATSPEED : DINT := 65536;
    MAXPLATS : DINT := 30;
    VDOORSPEED : DINT := 131072;
    VDOORWAIT : DINT := 150;
    CEILSPEED : DINT := 65536;
    MAXCEILINGS : DINT := 30;
    FLOORSPEED : DINT := 65536;
    KEY_RIGHTARROW : DINT := 174;
    KEY_LEFTARROW : DINT := 172;
    KEY_UPARROW : DINT := 173;
    KEY_DOWNARROW : DINT := 175;
    KEY_STRAFE_L : DINT := 160;
    KEY_STRAFE_R : DINT := 161;
    KEY_USE : DINT := 162;
    KEY_FIRE : DINT := 163;
    KEY_PAUSE : DINT := 255;
    KEY_RSHIFT : DINT := 182;
    KEY_RALT : DINT := 184;
    DEH_INITIAL_HEALTH : DINT := 100;
    DEH_INITIAL_BULLETS : DINT := 50;
    DEH_MAX_HEALTH : DINT := 200;
    DEH_MAX_ARMOR : DINT := 200;
    DEH_GREEN_ARMOR_CLASS : DINT := 1;
    DEH_BLUE_ARMOR_CLASS : DINT := 2;
    DEH_MAX_SOULSPHERE : DINT := 200;
    DEH_SOULSPHERE_HEALTH : DINT := 100;
    DEH_MEGASPHERE_HEALTH : DINT := 200;
    DEH_GOD_MODE_HEALTH : DINT := 100;
    DEH_IDFA_ARMOR : DINT := 200;
    DEH_IDFA_ARMOR_CLASS : DINT := 2;
    DEH_IDKFA_ARMOR : DINT := 200;
    DEH_IDKFA_ARMOR_CLASS : DINT := 2;
    DEH_BFG_CELLS_PER_SHOT : DINT := 40;
    DEH_SPECIES_INFIGHTING : DINT := 0;
    FLOATSPEED : DINT := 262144;
    MAXHEALTH : DINT := 100;
    VIEWHEIGHT : DINT := 2686976;
    MAPBLOCKSIZE : DINT := 8388608;
    MAPBLOCKSHIFT : DINT := 23;
    MAPBTOFRAC : DINT := 7;
    MAXRADIUS : DINT := 2097152;
    GRAVITY : DINT := 65536;
    MAXMOVE : DINT := 1966080;
    USERANGE : DINT := 4194304;
    MELEERANGE : DINT := 4194304;
    MISSILERANGE : DINT := 134217728;
    BASETHRESHOLD : DINT := 100;
    ITEMQUESIZE : DINT := 128;
    MAXINTERCEPTS : DINT := 189;
    PT_ADDLINES : DINT := 1;
    PT_ADDTHINGS : DINT := 2;
    PT_EARLYOUT : DINT := 4;
    MAXSPECIALCROSS : DINT := 20;
    FATSPREAD : DINT := 134217728;
    SKULLSPEED : DINT := 1310720;
    BONUSADD : DINT := 6;
    STOPSPEED : DINT := 4096;
    FRICTION : DINT := 59392;
    LOWERSPEED : DINT := 393216;
    RAISESPEED : DINT := 393216;
    WEAPONBOTTOM : DINT := 8388608;
    WEAPONTOP : DINT := 2097152;
    MAXLINEANIMS : DINT := 64;
    MAX_ADJOINING_SECTORS : DINT := 20;
    INVERSECOLORMAP : DINT := 32;
    MAXBOB : DINT := 1048576;
    ANG5 : DWORD := 16#38E38E3;
    TURBOTHRESHOLD : DINT := 50;
    SLOWTURNTICS : DINT := 6;
    NUMKEYS : DINT := 256;
    BODYQUESIZE : DINT := 32;
    DEMOMARKER : DINT := 128;
    TEXTSPEED : DINT := 3;
    TEXTWAIT : DINT := 250;
    DOOM1 : DINT := 0;
    DOOM2 : DINT := 1;
    PACK_TNT : DINT := 2;
    PACK_PLUT : DINT := 3;
    SHAREWARE : DINT := 0;
    REGISTERED : DINT := 1;
    COMMERCIAL : DINT := 2;
    RETAIL : DINT := 3;
    EXE_DOOM_1_9 : DINT := 4;
    EXE_HACX : DINT := 5;
    EXE_ULTIMATE : DINT := 6;
    EXE_FINAL : DINT := 7;
    EXE_FINAL2 : DINT := 8;
    EXE_CHEX : DINT := 9;
    SK_BABY : DINT := 0;
    SK_EASY : DINT := 1;
    SK_NIGHTMARE : DINT := 4;
    GS_LEVEL : DINT := 0;
    GS_INTERMISSION : DINT := 1;
    GS_FINALE : DINT := 2;
    GS_DEMOSCREEN : DINT := 3;
    GA_NOTHING : DINT := 0;
    GA_LOADLEVEL : DINT := 1;
    GA_NEWGAME : DINT := 2;
    GA_LOADGAME : DINT := 3;
    GA_SAVEGAME : DINT := 4;
    GA_PLAYDEMO : DINT := 5;
    GA_COMPLETED : DINT := 6;
    GA_VICTORY : DINT := 7;
    GA_WORLDDONE : DINT := 8;
    IT_BLUECARD : DINT := 0;
    IT_YELLOWCARD : DINT := 1;
    IT_REDCARD : DINT := 2;
    IT_BLUESKULL : DINT := 3;
    IT_YELLOWSKULL : DINT := 4;
    IT_REDSKULL : DINT := 5;
    NUMCARDS : DINT := 6;
    WP_FIST : DINT := 0;
    WP_PISTOL : DINT := 1;
    WP_SHOTGUN : DINT := 2;
    WP_CHAINGUN : DINT := 3;
    WP_MISSILE : DINT := 4;
    WP_PLASMA : DINT := 5;
    WP_BFG : DINT := 6;
    WP_CHAINSAW : DINT := 7;
    WP_SUPERSHOTGUN : DINT := 8;
    NUMWEAPONS : DINT := 9;
    WP_NOCHANGE : DINT := 10;
    AM_CLIP : DINT := 0;
    AM_SHELL : DINT := 1;
    AM_CELL : DINT := 2;
    AM_MISL : DINT := 3;
    NUMAMMO : DINT := 4;
    AM_NOAMMO : DINT := 5;
    PW_INVULNERABILITY : DINT := 0;
    PW_STRENGTH : DINT := 1;
    PW_INVISIBILITY : DINT := 2;
    PW_IRONFEET : DINT := 3;
    PW_ALLMAP : DINT := 4;
    PW_INFRARED : DINT := 5;
    NUMPOWERS : DINT := 6;
    INVULNTICS : DINT := 1050;
    INVISTICS : DINT := 2100;
    INFRATICS : DINT := 4200;
    IRONTICS : DINT := 2100;
    ML_THINGS : DINT := 1;
    ML_LINEDEFS : DINT := 2;
    ML_SIDEDEFS : DINT := 3;
    ML_VERTEXES : DINT := 4;
    ML_SEGS : DINT := 5;
    ML_SSECTORS : DINT := 6;
    ML_NODES : DINT := 7;
    ML_SECTORS : DINT := 8;
    ML_REJECT : DINT := 9;
    ML_BLOCKMAP : DINT := 10;
    S_NULL : DINT := 0;
    S_CHAIN1 : DINT := 52;
    S_SAW : DINT := 67;
    S_BLOOD2 : DINT := 91;
    S_BLOOD3 : DINT := 92;
    S_PUFF3 : DINT := 95;
    S_PLAY : DINT := 149;
    S_PLAY_RUN1 : DINT := 150;
    S_PLAY_ATK1 : DINT := 154;
    S_PLAY_ATK2 : DINT := 155;
    S_VILE_HEAL1 : DINT := 266;
    S_SARG_RUN1 : DINT := 477;
    S_SARG_PAIN2 : DINT := 489;
    S_BRAINEXPLODE1 : DINT := 799;
    S_GIBS : DINT := 895;
    NUMSTATES : DINT := 967;
    MT_PLAYER : DINT := 0;
    MT_VILE : DINT := 3;
    MT_FIRE : DINT := 4;
    MT_UNDEAD : DINT := 5;
    MT_TRACER : DINT := 6;
    MT_SMOKE : DINT := 7;
    MT_FATSO : DINT := 8;
    MT_FATSHOT : DINT := 9;
    MT_TROOP : DINT := 11;
    MT_SERGEANT : DINT := 12;
    MT_SHADOWS : DINT := 13;
    MT_HEAD : DINT := 14;
    MT_BRUISER : DINT := 15;
    MT_BRUISERSHOT : DINT := 16;
    MT_KNIGHT : DINT := 17;
    MT_SKULL : DINT := 18;
    MT_SPIDER : DINT := 19;
    MT_BABY : DINT := 20;
    MT_CYBORG : DINT := 21;
    MT_PAIN : DINT := 22;
    MT_BOSSTARGET : DINT := 27;
    MT_SPAWNSHOT : DINT := 28;
    MT_SPAWNFIRE : DINT := 29;
    MT_TROOPSHOT : DINT := 31;
    MT_HEADSHOT : DINT := 32;
    MT_ROCKET : DINT := 33;
    MT_PLASMA : DINT := 34;
    MT_BFG : DINT := 35;
    MT_ARACHPLAZ : DINT := 36;
    MT_PUFF : DINT := 37;
    MT_BLOOD : DINT := 38;
    MT_TFOG : DINT := 39;
    MT_IFOG : DINT := 40;
    MT_TELEPORTMAN : DINT := 41;
    MT_EXTRABFG : DINT := 42;
    MT_INV : DINT := 56;
    MT_INS : DINT := 58;
    MT_CLIP : DINT := 63;
    MT_CHAINGUN : DINT := 73;
    MT_SHOTGUN : DINT := 77;
    NUMMOBJTYPES : DINT := 137;
    PS_WEAPON : DINT := 0;
    PS_FLASH : DINT := 1;
    NUMPSPRITES : DINT := 2;
    MF_SPECIAL : DWORD := 16#1;
    MF_SOLID : DWORD := 16#2;
    MF_SHOOTABLE : DWORD := 16#4;
    MF_NOSECTOR : DWORD := 16#8;
    MF_NOBLOCKMAP : DWORD := 16#10;
    MF_AMBUSH : DWORD := 16#20;
    MF_JUSTHIT : DWORD := 16#40;
    MF_JUSTATTACKED : DWORD := 16#80;
    MF_SPAWNCEILING : DWORD := 16#100;
    MF_NOGRAVITY : DWORD := 16#200;
    MF_DROPOFF : DWORD := 16#400;
    MF_PICKUP : DWORD := 16#800;
    MF_NOCLIP : DWORD := 16#1000;
    MF_FLOAT : DWORD := 16#4000;
    MF_TELEPORT : DWORD := 16#8000;
    MF_MISSILE : DWORD := 16#10000;
    MF_DROPPED : DWORD := 16#20000;
    MF_SHADOW : DWORD := 16#40000;
    MF_NOBLOOD : DWORD := 16#80000;
    MF_CORPSE : DWORD := 16#100000;
    MF_INFLOAT : DWORD := 16#200000;
    MF_COUNTKILL : DWORD := 16#400000;
    MF_COUNTITEM : DWORD := 16#800000;
    MF_SKULLFLY : DWORD := 16#1000000;
    MF_NOTDMATCH : DWORD := 16#2000000;
    MF_TRANSSHIFT : DINT := 26;
    PST_LIVE : DINT := 0;
    PST_DEAD : DINT := 1;
    PST_REBORN : DINT := 2;
    CF_NOCLIP : DWORD := 16#1;
    CF_GODMODE : DWORD := 16#2;
    CF_NOMOMENTUM : DWORD := 16#4;
    EV_KEYDOWN : DINT := 0;
    EV_KEYUP : DINT := 1;
    BT_ATTACK : DWORD := 16#1;
    BT_USE : DWORD := 16#2;
    BT_SPECIAL : DWORD := 16#80;
    BT_SPECIALMASK : DWORD := 16#3;
    BT_CHANGE : DWORD := 16#4;
    BT_WEAPONMASK : DWORD := 16#38;
    BT_WEAPONSHIFT : DINT := 3;
    BTS_PAUSE : DWORD := 16#1;
    BTS_SAVEGAME : DWORD := 16#2;
    BTS_SAVEMASK : DWORD := 16#1C;
    BTS_SAVESHIFT : DINT := 2;
    ST_HORIZONTAL : DINT := 0;
    ST_VERTICAL : DINT := 1;
    ST_POSITIVE : DINT := 2;
    ST_NEGATIVE : DINT := 3;
    TOP : DINT := 0;
    MIDDLE : DINT := 1;
    BOTTOM : DINT := 2;
    UP : DINT := 0;
    DOWN : DINT := 1;
    WAITING : DINT := 2;
    IN_STASIS : DINT := 3;
    PERPETUAL_RAISE : DINT := 0;
    DOWN_WAIT_UP_STAY : DINT := 1;
    RAISE_AND_CHANGE : DINT := 2;
    RAISE_TO_NEAREST_AND_CHANGE : DINT := 3;
    BLAZE_DWUS : DINT := 4;
    VLD_NORMAL : DINT := 0;
    VLD_CLOSE30_THEN_OPEN : DINT := 1;
    VLD_CLOSE : DINT := 2;
    VLD_OPEN : DINT := 3;
    VLD_RAISE_IN5_MINS : DINT := 4;
    VLD_BLAZE_RAISE : DINT := 5;
    VLD_BLAZE_OPEN : DINT := 6;
    VLD_BLAZE_CLOSE : DINT := 7;
    LOWER_TO_FLOOR : DINT := 0;
    RAISE_TO_HIGHEST : DINT := 1;
    LOWER_AND_CRUSH : DINT := 2;
    CRUSH_AND_RAISE : DINT := 3;
    FAST_CRUSH_AND_RAISE : DINT := 4;
    SILENT_CRUSH_AND_RAISE : DINT := 5;
    LOWER_FLOOR : DINT := 0;
    LOWER_FLOOR_TO_LOWEST : DINT := 1;
    TURBO_LOWER : DINT := 2;
    RAISE_FLOOR : DINT := 3;
    RAISE_FLOOR_TO_NEAREST : DINT := 4;
    RAISE_TO_TEXTURE : DINT := 5;
    LOWER_AND_CHANGE : DINT := 6;
    RAISE_FLOOR24 : DINT := 7;
    RAISE_FLOOR24_AND_CHANGE : DINT := 8;
    RAISE_FLOOR_CRUSH : DINT := 9;
    RAISE_FLOOR_TURBO : DINT := 10;
    DONUT_RAISE : DINT := 11;
    RAISE_FLOOR512 : DINT := 12;
    BUILD8 : DINT := 0;
    TURBO16 : DINT := 1;
    OK : DINT := 0;
    CRUSHED : DINT := 1;
    PASTDEST : DINT := 2;
    CHT_MUS : DINT := 0;
    CHT_GOD : DINT := 1;
    CHT_AMMO : DINT := 2;
    CHT_AMMONOKEY : DINT := 3;
    CHT_NOCLIP : DINT := 4;
    CHT_COMMERCIAL_NOCLIP : DINT := 5;
    CHT_POWERUPV : DINT := 6;
    CHT_POWERUP : DINT := 12;
    CHT_CHOPPERS : DINT := 13;
    CHT_CLEV : DINT := 14;
    CHT_MYPOS : DINT := 15;
    MUS_E1M1 : DINT := 1;
    MUS_INTER : DINT := 28;
    MUS_INTRO : DINT := 29;
    MUS_BUNNY : DINT := 30;
    MUS_VICTOR : DINT := 31;
    MUS_INTROA : DINT := 32;
    MUS_RUNNIN : DINT := 33;
    MUS_EVIL : DINT := 63;
    MUS_READ_M : DINT := 65;
    MUS_DM2TTL : DINT := 66;
    MUS_DM2INT : DINT := 67;
    SFX_PISTOL : DINT := 1;
    SFX_SHOTGN : DINT := 2;
    SFX_SGCOCK : DINT := 3;
    SFX_DSHTGN : DINT := 4;
    SFX_DBOPN : DINT := 5;
    SFX_DBCLS : DINT := 6;
    SFX_DBLOAD : DINT := 7;
    SFX_PLASMA : DINT := 8;
    SFX_BFG : DINT := 9;
    SFX_SAWUP : DINT := 10;
    SFX_SAWIDL : DINT := 11;
    SFX_SAWFUL : DINT := 12;
    SFX_SAWHIT : DINT := 13;
    SFX_RLAUNC : DINT := 14;
    SFX_FIRSHT : DINT := 16;
    SFX_PSTART : DINT := 18;
    SFX_PSTOP : DINT := 19;
    SFX_DOROPN : DINT := 20;
    SFX_DORCLS : DINT := 21;
    SFX_STNMOV : DINT := 22;
    SFX_SWTCHN : DINT := 23;
    SFX_SWTCHX : DINT := 24;
    SFX_SLOP : DINT := 31;
    SFX_ITEMUP : DINT := 32;
    SFX_WPNUP : DINT := 33;
    SFX_OOF : DINT := 34;
    SFX_TELEPT : DINT := 35;
    SFX_POSIT1 : DINT := 36;
    SFX_BGSIT1 : DINT := 39;
    SFX_SKLATK : DINT := 51;
    SFX_SGTATK : DINT := 52;
    SFX_SKEPCH : DINT := 53;
    SFX_VILATK : DINT := 54;
    SFX_CLAW : DINT := 55;
    SFX_SKESWG : DINT := 56;
    SFX_PLDETH : DINT := 57;
    SFX_PDIEHI : DINT := 58;
    SFX_PODTH1 : DINT := 59;
    SFX_BGDTH1 : DINT := 62;
    SFX_BSPWLK : DINT := 79;
    SFX_NOWAY : DINT := 81;
    SFX_BAREXP : DINT := 82;
    SFX_PUNCH : DINT := 83;
    SFX_HOOF : DINT := 84;
    SFX_METAL : DINT := 85;
    SFX_BDOPN : DINT := 88;
    SFX_BDCLS : DINT := 89;
    SFX_ITMBK : DINT := 90;
    SFX_FLAME : DINT := 91;
    SFX_FLAMST : DINT := 92;
    SFX_GETPOW : DINT := 93;
    SFX_BOSPIT : DINT := 94;
    SFX_BOSCUB : DINT := 95;
    SFX_BOSSIT : DINT := 96;
    SFX_BOSPN : DINT := 97;
    SFX_BOSDTH : DINT := 98;
    SFX_MANATK : DINT := 99;
    SFX_SKEATK : DINT := 107;
    DI_EAST : DINT := 0;
    DI_NORTH : DINT := 2;
    DI_WEST : DINT := 4;
    DI_SOUTH : DINT := 6;
    DI_SOUTHEAST : DINT := 7;
    DI_NODIR : DINT := 8;
    BOXTOP : DINT := 0;
    BOXBOTTOM : DINT := 1;
    BOXLEFT : DINT := 2;
    BOXRIGHT : DINT := 3;
    F_STAGE_TEXT : DINT := 0;
    F_STAGE_ARTSCREEN : DINT := 1;
    F_STAGE_CAST : DINT := 2;
    // ---- functions that are called by number, see FB_DoomActions
    F_PIT_ADD_LINE_INTERCEPTS : DINT := 75;
    F_PIT_ADD_THING_INTERCEPTS : DINT := 76;
    F_PIT_CHANGE_SECTOR : DINT := 77;
    F_PIT_CHECK_LINE : DINT := 78;
    F_PIT_CHECK_THING : DINT := 79;
    F_PIT_RADIUS_ATTACK : DINT := 80;
    F_PIT_STOMP_THING : DINT := 81;
    F_PIT_VILE_CHECK : DINT := 82;
    F_PTR_AIM_TRAVERSE : DINT := 83;
    F_PTR_SHOOT_TRAVERSE : DINT := 84;
    F_PTR_SLIDE_TRAVERSE : DINT := 85;
    F_PTR_USE_TRAVERSE : DINT := 86;
    F_P_MOBJ_THINKER : DINT := 87;
    F_T_FIRE_FLICKER : DINT := 88;
    F_T_GLOW : DINT := 89;
    F_T_LIGHT_FLASH : DINT := 90;
    F_T_MOVE_CEILING : DINT := 91;
    F_T_MOVE_FLOOR : DINT := 92;
    F_T_PLAT_RAISE : DINT := 93;
    F_T_STROBE_FLASH : DINT := 94;
    F_T_VERTICAL_DOOR : DINT := 95;
END_VAR
''', None, None),
("gvl", "GVL_DoomGame", '''{attribute 'qualified_only'}
// Between the game and any display. PRG_DoomGame fills the next slot and
// then raises udiNewest; a display copies slot (udiNewest MOD 4).
VAR_GLOBAL
    arPictures : ARRAY[0..3] OF ST_DoomPicture;
    udiNewest : UDINT; // 0 = none yet
    eSoundCard : E_SoundCard := E_SoundCard.WAVETABLE; // which card plays the music at the start. Also a choice on the web page
    xSoundEffects : BOOL := TRUE; // FALSE = no sound effects, only the music. Also a choice on the web page
    arKeys : ARRAY[0..31] OF BYTE; // one bit per DOOM key, 1 = held down
END_VAR
''', None, None),
("gvl", "GVL_DoomGameMusic", '''{attribute 'qualified_only'}
// The music, as it is made: sample n is in ariMusic[n MOD 16384]
VAR_GLOBAL
    ariMusic : ARRAY[0..16383] OF INT; // left
    ariMusicRight : ARRAY[0..16383] OF INT; // the Yamaha chip makes both the same
    xSoundFont : BOOL; // the instruments of the wavetable card are on the PLC
    udiMade : UDINT; // number of samples made so far
END_VAR
VAR_GLOBAL CONSTANT
    RATE : DINT := 49716; // samples per second, the speed of the Yamaha chip
END_VAR
''', None, None),
("gvl", "GVL_DoomGamePage", '''{attribute 'qualified_only'}
// The web page, one line per string
VAR_GLOBAL CONSTANT
    LAST_LINE : DINT := 191;
    arsPage : ARRAY[0..191] OF STRING(250) := [
        '<!DOCTYPE html>$N',
        '<html lang="en"><head><meta charset="utf-8">$N',
        '<meta name="viewport" content="width=device-width">$N',
        '<title>DOOM on CODESYS by Aliazzzz</title>$N',
        '<style>$N',
        'html,body{height:100%;margin:0;background:#111;color:#ddd;font:16px/1.4 Consolas,Menlo,monospace}$N',
        'body{display:flex;flex-direction:column}$N',
        'header,footer{padding:8px 16px}$N',
        'footer p{margin:6px 0 0}label{margin-right:28px}select{font:inherit;color:#ddd;background:#222;border:1px solid #666;padding:2px 6px}$N',
        'main{flex:1;min-height:0;position:relative}$N',
        'canvas{position:absolute;inset:0;margin:auto;image-rendering:pixelated;background:#000}$N',
        '</style></head><body>$N',
        '<header><b id="fps">--</b> pictures per second from the PLC <span id="hint">Press a key or click for sound</span> <span id="msg">Connecting...</span></header>$N',
        '<main id="box"><canvas id="view" width="320" height="200" role="img" aria-label="DOOM"></canvas></main>$N',
        '<footer>Arrows: walk and turn. Ctrl: fire. Space: open. Shift: run. , and . : step sideways. 1-7: weapon. Esc: menu. Enter: choose. Tab: map. F2: save. F3: load.$N',
        '<p><label>Music card: <select id="card"><option value="0">Off</option><option value="1">OPL2 (AdLib / Sound Blaster)</option>$N',
        '<option value="2" id="wave" disabled>Wavetable (AWE32 style)</option></select></label>$N',
        '<label>Sound effects: <select id="sfx"><option value="0">Off</option><option value="1">On</option></select></label></p></footer>$N',
        '<script>$N',
        'const el = n => document.getElementById(n), cv = el("view"), g = cv.getContext("2d");$N',
        'const img = g.createImageData(320, 200), px = new Uint32Array(img.data.buffer), pal = new Uint32Array(256);$N',
        'const SIZE = 64824; // without the music behind it$N',
        'let got = 0, fresh = null;$N',
        'function size() {$N',
        'const b = el("box"), w = Math.min(b.clientWidth, b.clientHeight * 4 / 3);$N',
        'cv.style.width = w + "px"; cv.style.height = w * 3 / 4 + "px";$N',
        '}$N',
        'addEventListener("resize", size); size();$N',
        'function draw() {$N',
        'requestAnimationFrame(draw);$N',
        'if (!fresh) return;$N',
        'const d = fresh; fresh = null;$N',
        'for (let i = 0; i < 256; i++) pal[i] = 0xff000000 | d[10 + 3 * i] << 16 | d[9 + 3 * i] << 8 | d[8 + 3 * i];$N',
        'for (let i = 0; i < 64000; i++) px[i] = pal[d[776 + i]];$N',
        'g.putImageData(img, 0, 0);$N',
        '}$N',
        'requestAnimationFrame(draw);$N',
        'setInterval(() => { el("fps").textContent = got; got = 0; }, 1000);$N',
        '// Sound: the page loads all sounds once, the PLC only says which one plays, how loud, and where$N',
        'const sounds = [], voices = []; let ac = null, seen = null;$N',
        'function on() {$N',
        'try {$N',
        'if (!ac) { ac = new AudioContext(); ac.onstatechange = () => { el("hint").hidden = ac.state === "running"; }; }$N',
        'if (ac.state !== "running") ac.resume();$N',
        'if (!mc) mc = new AudioContext({sampleRate: RATE});$N',
        'if (mc.state !== "running") mc.resume();$N',
        '} catch (e) {}$N',
        '}$N',
        'addEventListener("click", on);$N',
        'async function load() {$N',
        'try {$N',
        'const r = await fetch("/w", {cache: "no-store"});$N',
        'if (!r.ok) return;$N',
        'const v = new DataView(await r.arrayBuffer());$N',
        'for (let p = 0; p + 8 < v.byteLength; p += 8 + v.getInt32(p + 4, true)) {$N',
        '// A sound of the WAD: 8 bytes with rate and length, 16 empty samples, the sound, 16 empty samples$N',
        'const n = v.getUint32(p + 12, true) - 32, a = new AudioBuffer({length: n, sampleRate: v.getUint16(p + 10, true)}), to = a.getChannelData(0);$N',
        'for (let i = 0; i < n; i++) to[i] = (v.getUint8(p + 32 + i) - 128) / 128;$N',
        'sounds[v.getInt32(p, true)] = a;$N',
        '}$N',
        '} catch (e) {}$N',
        '}$N',
        'function quiet() { voices.forEach((x, i) => { if (x) x.s.stop(); voices[i] = null; }); }$N',
        'function hear(d) {$N',
        'for (let i = 0, p = 64776; i < 8; i++, p += 4) {$N',
        'let x = voices[i];$N',
        'if (seen && d[p + 3] !== seen[i]) {$N',
        'if (x) x.s.stop();$N',
        'x = voices[i] = null;$N',
        'if (sfx && d[p] && sounds[d[p]] && ac && ac.state === "running") {$N',
        'x = voices[i] = {s: ac.createBufferSource(), l: ac.createGain(), r: ac.createGain()};$N',
        'const m = ac.createChannelMerger(2);$N',
        'x.s.buffer = sounds[d[p]]; x.s.connect(x.l); x.s.connect(x.r); x.l.connect(m, 0, 0); x.r.connect(m, 0, 1); m.connect(ac.destination);$N',
        'x.s.start();$N',
        '}$N',
        '}$N',
        'if (x) { x.l.gain.value = d[p + 1] / 255; x.r.gain.value = d[p + 2] / 255; }$N',
        '}$N',
        'seen = [0, 1, 2, 3, 4, 5, 6, 7].map(i => d[64779 + 4 * i]);$N',
        '}$N',
        '// Music: the PLC calculates it, the page plays blocks of 20 ms, 150 ms later. All times in samples$N',
        'const RATE = 49716; // the speed of the Yamaha chip$N',
        'let mc = null, mat = 0, mfill = 0, mlead = 0;$N',
        'const mbuf = [new Float32Array(16384), new Float32Array(16384)]; // left and right$N',
        'function music(v, p, c, w) { // w: 1 = both sides the same, 2 = stereo$N',
        'if (!mc || mc.state !== "running") { mat = mfill = 0; return; }$N',
        'for (let i = 0; i < c; i++, p += 2 * w) {$N',
        'mbuf[0][mfill] = v.getInt16(p, true) / 16384; mbuf[1][mfill++] = v.getInt16(p + 2 * w - 2, true) / 16384;$N',
        '}$N',
        'if (mfill < RATE / 50) return;$N',
        'const now = mc.currentTime * RATE, want = RATE * 0.15, n = mfill; mfill = 0;$N',
        'if (mat < now) { mat = Math.ceil(now + want); mlead = want; }$N',
        'if (mat - now > RATE / 2) return; // the network stood still: skip what came too late$N',
        '// The clocks differ a little: make this block one sample longer or shorter$N',
        'mlead += (mat - now - mlead) / 50;$N',
        'const m = n + (mlead - want > RATE / 20 ? -1 : want - mlead > RATE / 20 ? 1 : 0);$N',
        'const b = mc.createBuffer(2, m, RATE), s = mc.createBufferSource();$N',
        'mbuf.forEach((x, side) => {$N',
        'const y = b.getChannelData(side);$N',
        'for (let i = 0; i < m; i++) {$N',
        'const t = i * (n - 1) / (m - 1), k = Math.floor(t);$N',
        'y[i] = x[k] + (x[Math.min(k + 1, n - 1)] - x[k]) * (t - k);$N',
        '}$N',
        '});$N',
        's.buffer = b; s.connect(mc.destination); s.start(mat / RATE);$N',
        'mat += m;$N',
        '}$N',
        '// The two choices. The PLC says what it uses, so all pages show the same$N',
        'let card = -1, font = -1, sfx = -1;$N',
        'function show(c, f, e) {$N',
        'if (f !== font) {$N',
        'font = f; el("wave").disabled = !f;$N',
        'el("wave").textContent = "Wavetable (AWE32 style)" + (f ? "" : ": TimGM6mb.sf2 is not on the PLC");$N',
        '}$N',
        'if (c !== card) { card = c; el("card").value = c; }$N',
        'if (e !== sfx) { sfx = e; el("sfx").value = e; if (!e) quiet(); }$N',
        '}$N',
        'el("card").onchange = async e => {$N',
        'e.target.blur(); // the keys are for the game$N',
        'try { if ((await fetch("/c" + e.target.value, {cache: "no-store"})).ok) return; } catch (x) {}$N',
        'e.target.value = card;$N',
        '};$N',
        'el("sfx").onchange = async e => {$N',
        'e.target.blur();$N',
        'try { if ((await fetch("/e" + e.target.value, {cache: "no-store"})).ok) return; } catch (x) {}$N',
        'e.target.value = sfx;$N',
        '};$N',
        'const codes = {ArrowRight: 0xae, ArrowLeft: 0xac, ArrowUp: 0xad, ArrowDown: 0xaf, Comma: 0xa0, Period: 0xa1,$N',
        'Space: 0xa2, ControlLeft: 0xa3, ControlRight: 0xa3, Escape: 27, Enter: 13, Tab: 9, Backspace: 0x7f,$N',
        'ShiftLeft: 0xb6, ShiftRight: 0xb6, Minus: 45, Equal: 61};$N',
        'for (let i = 0; i < 10; i++) codes["Digit" + i] = 48 + i;$N',
        'for (const i of [1, 2, 3, 4, 6, 7, 8, 9, 10]) codes["F" + i] = 0xba + i; // F5 and F11 stay with the browser$N',
        'const letters = {};$N',
        'const held = new Uint8Array(32), todo = [];$N',
        'let busy = false;$N',
        'async function send() {$N',
        'if (busy) return;$N',
        'busy = true;$N',
        'while (todo.length) {$N',
        'try { await fetch("/k" + todo[0], {cache: "no-store"}); } catch (e) {}$N',
        'todo.shift();$N',
        '}$N',
        'busy = false;$N',
        '}$N',
        'function push() { todo.push([...held].map(x => x.toString(16).padStart(2, "0")).join("")); send(); }$N',
        'function key(e, down) {$N',
        'if (down) on();$N',
        '// A letter is what the keyboard prints, and its key stays that letter until it is released$N',
        'if (down && !e.altKey && !e.metaKey && e.key.length === 1 && /[a-z]/i.test(e.key)) letters[e.code] = letters[e.code] || e.key.toLowerCase().charCodeAt(0);$N',
        'const c = letters[e.code] || codes[e.code];$N',
        'if (!down) delete letters[e.code];$N',
        'if (!c) return;$N',
        'e.preventDefault();$N',
        'const m = 1 << (c & 7), was = held[c >> 3] & m;$N',
        'if (!!was === down) return;$N',
        'held[c >> 3] ^= m; push();$N',
        '}$N',
        'addEventListener("keydown", e => key(e, true));$N',
        'addEventListener("keyup", e => key(e, false));$N',
        'addEventListener("blur", () => { held.fill(0); for (const k in letters) delete letters[k]; push(); });$N',
        'setInterval(() => { if (!todo.length && held.some(x => x)) push(); }, 200);$N',
        'async function run() {$N',
        'seen = null;$N',
        'const r = (await fetch("/s", {cache: "no-store"})).body.getReader();$N',
        'let b = new Uint8Array(1 << 18), n = 0;$N',
        'for (;;) {$N',
        'const {done, value} = await r.read();$N',
        'if (done) return;$N',
        'if (n + value.length > b.length) { const x = new Uint8Array((n + value.length) * 2); x.set(b.subarray(0, n)); b = x; }$N',
        'b.set(value, n); n += value.length;$N',
        'let p = 0;$N',
        'while (n - p >= SIZE) {$N',
        'if (b[p] !== 68 || b[p + 1] !== 79) throw 0;$N',
        'const v = new DataView(b.buffer, p), c = v.getInt32(64820, true), which = v.getInt32(64808, true), w = which === 2 ? 2 : 1, all = SIZE + 2 * w * c;$N',
        'if (n - p < all) break;$N',
        'fresh = b.slice(p, p + SIZE); got++;$N',
        'show(which, v.getInt32(64812, true), v.getInt32(64816, true));$N',
        'music(v, SIZE, c, w);$N',
        'p += all;$N',
        'if (!seen) load();$N',
        'hear(fresh);$N',
        'el("msg").textContent = "";$N',
        '}$N',
        'b.copyWithin(0, p, n); n -= p;$N',
        '}$N',
        '}$N',
        '(async () => { for (;;) {$N',
        'try { await run(); } catch (e) {}$N',
        'el("msg").textContent = "No connection to the PLC, trying again...";$N',
        'await new Promise(f => setTimeout(f, 1000));$N',
        '} })();$N',
        '</script></body></html>$N'];
END_VAR
''', None, None),
("gvl", "GVL_DoomTables", '''{attribute 'qualified_only'}
// DOOM's tables
VAR_GLOBAL
    arRndtable : ARRAY[0..255] OF BYTE := [ // random numbers
        0, 8, 109, 220, 222, 241, 149, 107, 75, 248, 254, 140, 16, 66, 74, 21,
        211, 47, 80, 242, 154, 27, 205, 128, 161, 89, 77, 36, 95, 110, 85, 48,
        212, 140, 211, 249, 22, 79, 200, 50, 28, 188, 52, 140, 202, 120, 68, 145,
        62, 70, 184, 190, 91, 197, 152, 224, 149, 104, 25, 178, 252, 182, 202, 182,
        141, 197, 4, 81, 181, 242, 145, 42, 39, 227, 156, 198, 225, 193, 219, 93,
        122, 175, 249, 0, 175, 143, 70, 239, 46, 246, 163, 53, 163, 109, 168, 135,
        2, 235, 25, 92, 20, 145, 138, 77, 69, 166, 78, 176, 173, 212, 166, 113,
        94, 161, 41, 50, 239, 49, 111, 164, 70, 60, 2, 37, 171, 75, 136, 156,
        11, 56, 42, 146, 138, 229, 73, 146, 77, 61, 98, 196, 135, 106, 63, 197,
        195, 86, 96, 203, 113, 101, 170, 247, 181, 113, 80, 250, 108, 7, 255, 237,
        129, 226, 79, 107, 112, 166, 103, 241, 24, 223, 239, 120, 198, 58, 60, 82,
        128, 3, 184, 66, 143, 224, 145, 224, 81, 206, 163, 45, 63, 90, 168, 114,
        59, 33, 159, 95, 28, 139, 123, 98, 125, 196, 15, 70, 194, 253, 54, 14,
        109, 226, 71, 17, 161, 93, 186, 87, 244, 138, 20, 52, 123, 251, 26, 36,
        17, 46, 52, 231, 232, 76, 31, 221, 84, 37, 216, 165, 212, 106, 197, 242,
        98, 43, 39, 175, 254, 145, 190, 84, 118, 222, 187, 136, 120, 163, 236, 249];
    arGammatable : ARRAY[0..1279] OF BYTE := [ // 5 levels of brightness
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16,
        17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
        33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48,
        49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64,
        65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80,
        81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96,
        97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112,
        113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128,
        128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143,
        144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159,
        160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175,
        176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191,
        192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207,
        208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223,
        224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239,
        240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255,
        2, 4, 5, 7, 8, 10, 11, 12, 14, 15, 16, 18, 19, 20, 21, 23,
        24, 25, 26, 27, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 40, 41,
        42, 44, 45, 46, 47, 48, 49, 50, 51, 52, 54, 55, 56, 57, 58, 59,
        60, 61, 62, 63, 64, 65, 66, 67, 69, 70, 71, 72, 73, 74, 75, 76,
        77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92,
        93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108,
        109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124,
        125, 126, 127, 128, 129, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139,
        140, 141, 142, 143, 144, 145, 146, 147, 148, 148, 149, 150, 151, 152, 153, 154,
        155, 156, 157, 158, 159, 160, 161, 162, 163, 163, 164, 165, 166, 167, 168, 169,
        170, 171, 172, 173, 174, 175, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184,
        185, 186, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 196, 197, 198,
        199, 200, 201, 202, 203, 204, 205, 205, 206, 207, 208, 209, 210, 211, 212, 213,
        214, 214, 215, 216, 217, 218, 219, 220, 221, 222, 222, 223, 224, 225, 226, 227,
        228, 229, 230, 230, 231, 232, 233, 234, 235, 236, 237, 237, 238, 239, 240, 241,
        242, 243, 244, 245, 245, 246, 247, 248, 249, 250, 251, 252, 252, 253, 254, 255,
        4, 7, 9, 11, 13, 15, 17, 19, 21, 22, 24, 26, 27, 29, 30, 32,
        33, 35, 36, 38, 39, 40, 42, 43, 45, 46, 47, 48, 50, 51, 52, 54,
        55, 56, 57, 59, 60, 61, 62, 63, 65, 66, 67, 68, 69, 70, 72, 73,
        74, 75, 76, 77, 78, 79, 80, 82, 83, 84, 85, 86, 87, 88, 89, 90,
        91, 92, 93, 94, 95, 96, 97, 98, 100, 101, 102, 103, 104, 105, 106, 107,
        108, 109, 110, 111, 112, 113, 114, 114, 115, 116, 117, 118, 119, 120, 121, 122,
        123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 133, 134, 135, 136, 137,
        138, 139, 140, 141, 142, 143, 144, 144, 145, 146, 147, 148, 149, 150, 151, 152,
        153, 153, 154, 155, 156, 157, 158, 159, 160, 160, 161, 162, 163, 164, 165, 166,
        166, 167, 168, 169, 170, 171, 172, 172, 173, 174, 175, 176, 177, 178, 178, 179,
        180, 181, 182, 183, 183, 184, 185, 186, 187, 188, 188, 189, 190, 191, 192, 193,
        193, 194, 195, 196, 197, 197, 198, 199, 200, 201, 201, 202, 203, 204, 205, 206,
        206, 207, 208, 209, 210, 210, 211, 212, 213, 213, 214, 215, 216, 217, 217, 218,
        219, 220, 221, 221, 222, 223, 224, 224, 225, 226, 227, 228, 228, 229, 230, 231,
        231, 232, 233, 234, 235, 235, 236, 237, 238, 238, 239, 240, 241, 241, 242, 243,
        244, 244, 245, 246, 247, 247, 248, 249, 250, 251, 251, 252, 253, 254, 254, 255,
        8, 12, 16, 19, 22, 24, 27, 29, 31, 34, 36, 38, 40, 41, 43, 45,
        47, 49, 50, 52, 53, 55, 57, 58, 60, 61, 63, 64, 65, 67, 68, 70,
        71, 72, 74, 75, 76, 77, 79, 80, 81, 82, 84, 85, 86, 87, 88, 90,
        91, 92, 93, 94, 95, 96, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107,
        108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123,
        124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 135, 136, 137, 138,
        139, 140, 141, 142, 143, 143, 144, 145, 146, 147, 148, 149, 150, 150, 151, 152,
        153, 154, 155, 155, 156, 157, 158, 159, 160, 160, 161, 162, 163, 164, 165, 165,
        166, 167, 168, 169, 169, 170, 171, 172, 173, 173, 174, 175, 176, 176, 177, 178,
        179, 180, 180, 181, 182, 183, 183, 184, 185, 186, 186, 187, 188, 189, 189, 190,
        191, 192, 192, 193, 194, 195, 195, 196, 197, 197, 198, 199, 200, 200, 201, 202,
        202, 203, 204, 205, 205, 206, 207, 207, 208, 209, 210, 210, 211, 212, 212, 213,
        214, 214, 215, 216, 216, 217, 218, 219, 219, 220, 221, 221, 222, 223, 223, 224,
        225, 225, 226, 227, 227, 228, 229, 229, 230, 231, 231, 232, 233, 233, 234, 235,
        235, 236, 237, 237, 238, 238, 239, 240, 240, 241, 242, 242, 243, 244, 244, 245,
        246, 246, 247, 247, 248, 249, 249, 250, 251, 251, 252, 253, 253, 254, 254, 255,
        16, 23, 28, 32, 36, 39, 42, 45, 48, 50, 53, 55, 57, 60, 62, 64,
        66, 68, 69, 71, 73, 75, 76, 78, 80, 81, 83, 84, 86, 87, 89, 90,
        92, 93, 94, 96, 97, 98, 100, 101, 102, 103, 105, 106, 107, 108, 109, 110,
        112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 128,
        128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143,
        143, 144, 145, 146, 147, 148, 149, 150, 150, 151, 152, 153, 154, 155, 155, 156,
        157, 158, 159, 159, 160, 161, 162, 163, 163, 164, 165, 166, 166, 167, 168, 169,
        169, 170, 171, 172, 172, 173, 174, 175, 175, 176, 177, 177, 178, 179, 180, 180,
        181, 182, 182, 183, 184, 184, 185, 186, 187, 187, 188, 189, 189, 190, 191, 191,
        192, 193, 193, 194, 195, 195, 196, 196, 197, 198, 198, 199, 200, 200, 201, 202,
        202, 203, 203, 204, 205, 205, 206, 207, 207, 208, 208, 209, 210, 210, 211, 211,
        212, 213, 213, 214, 214, 215, 216, 216, 217, 217, 218, 219, 219, 220, 220, 221,
        221, 222, 223, 223, 224, 224, 225, 225, 226, 227, 227, 228, 228, 229, 229, 230,
        230, 231, 232, 232, 233, 233, 234, 234, 235, 235, 236, 236, 237, 237, 238, 239,
        239, 240, 240, 241, 241, 242, 242, 243, 243, 244, 244, 245, 245, 246, 246, 247,
        247, 248, 248, 249, 249, 250, 250, 251, 251, 252, 252, 253, 254, 254, 255, 255];
    arnQuarter : ARRAY[0..2047] OF DINT := [ // the sine of 0 to 90 degrees, 65536 = 1
        25, 75, 125, 175, 226, 276, 326, 376,
        427, 477, 527, 578, 628, 678, 728, 779,
        829, 879, 929, 980, 1030, 1080, 1130, 1181,
        1231, 1281, 1331, 1382, 1432, 1482, 1532, 1583,
        1633, 1683, 1733, 1784, 1834, 1884, 1934, 1985,
        2035, 2085, 2135, 2186, 2236, 2286, 2336, 2387,
        2437, 2487, 2537, 2587, 2638, 2688, 2738, 2788,
        2839, 2889, 2939, 2989, 3039, 3090, 3140, 3190,
        3240, 3291, 3341, 3391, 3441, 3491, 3541, 3592,
        3642, 3692, 3742, 3792, 3843, 3893, 3943, 3993,
        4043, 4093, 4144, 4194, 4244, 4294, 4344, 4394,
        4445, 4495, 4545, 4595, 4645, 4695, 4745, 4796,
        4846, 4896, 4946, 4996, 5046, 5096, 5146, 5197,
        5247, 5297, 5347, 5397, 5447, 5497, 5547, 5597,
        5647, 5697, 5748, 5798, 5848, 5898, 5948, 5998,
        6048, 6098, 6148, 6198, 6248, 6298, 6348, 6398,
        6448, 6498, 6548, 6598, 6648, 6698, 6748, 6798,
        6848, 6898, 6948, 6998, 7048, 7098, 7148, 7198,
        7248, 7298, 7348, 7398, 7448, 7498, 7548, 7598,
        7648, 7697, 7747, 7797, 7847, 7897, 7947, 7997,
        8047, 8097, 8147, 8196, 8246, 8296, 8346, 8396,
        8446, 8496, 8545, 8595, 8645, 8695, 8745, 8794,
        8844, 8894, 8944, 8994, 9043, 9093, 9143, 9193,
        9243, 9292, 9342, 9392, 9442, 9491, 9541, 9591,
        9640, 9690, 9740, 9790, 9839, 9889, 9939, 9988,
        10038, 10088, 10137, 10187, 10237, 10286, 10336, 10386,
        10435, 10485, 10534, 10584, 10634, 10683, 10733, 10782,
        10832, 10882, 10931, 10981, 11030, 11080, 11129, 11179,
        11228, 11278, 11327, 11377, 11426, 11476, 11525, 11575,
        11624, 11674, 11723, 11773, 11822, 11872, 11921, 11970,
        12020, 12069, 12119, 12168, 12218, 12267, 12316, 12366,
        12415, 12464, 12514, 12563, 12612, 12662, 12711, 12760,
        12810, 12859, 12908, 12957, 13007, 13056, 13105, 13154,
        13204, 13253, 13302, 13351, 13401, 13450, 13499, 13548,
        13597, 13647, 13696, 13745, 13794, 13843, 13892, 13941,
        13990, 14040, 14089, 14138, 14187, 14236, 14285, 14334,
        14383, 14432, 14481, 14530, 14579, 14628, 14677, 14726,
        14775, 14824, 14873, 14922, 14971, 15020, 15069, 15118,
        15167, 15215, 15264, 15313, 15362, 15411, 15460, 15509,
        15557, 15606, 15655, 15704, 15753, 15802, 15850, 15899,
        15948, 15997, 16045, 16094, 16143, 16191, 16240, 16289,
        16338, 16386, 16435, 16484, 16532, 16581, 16629, 16678,
        16727, 16775, 16824, 16872, 16921, 16970, 17018, 17067,
        17115, 17164, 17212, 17261, 17309, 17358, 17406, 17455,
        17503, 17551, 17600, 17648, 17697, 17745, 17793, 17842,
        17890, 17939, 17987, 18035, 18084, 18132, 18180, 18228,
        18277, 18325, 18373, 18421, 18470, 18518, 18566, 18614,
        18663, 18711, 18759, 18807, 18855, 18903, 18951, 19000,
        19048, 19096, 19144, 19192, 19240, 19288, 19336, 19384,
        19432, 19480, 19528, 19576, 19624, 19672, 19720, 19768,
        19816, 19864, 19912, 19959, 20007, 20055, 20103, 20151,
        20199, 20246, 20294, 20342, 20390, 20438, 20485, 20533,
        20581, 20629, 20676, 20724, 20772, 20819, 20867, 20915,
        20962, 21010, 21057, 21105, 21153, 21200, 21248, 21295,
        21343, 21390, 21438, 21485, 21533, 21580, 21628, 21675,
        21723, 21770, 21817, 21865, 21912, 21960, 22007, 22054,
        22102, 22149, 22196, 22243, 22291, 22338, 22385, 22433,
        22480, 22527, 22574, 22621, 22668, 22716, 22763, 22810,
        22857, 22904, 22951, 22998, 23045, 23092, 23139, 23186,
        23233, 23280, 23327, 23374, 23421, 23468, 23515, 23562,
        23609, 23656, 23703, 23750, 23796, 23843, 23890, 23937,
        23984, 24030, 24077, 24124, 24171, 24217, 24264, 24311,
        24357, 24404, 24451, 24497, 24544, 24591, 24637, 24684,
        24730, 24777, 24823, 24870, 24916, 24963, 25009, 25056,
        25102, 25149, 25195, 25241, 25288, 25334, 25381, 25427,
        25473, 25520, 25566, 25612, 25658, 25705, 25751, 25797,
        25843, 25889, 25936, 25982, 26028, 26074, 26120, 26166,
        26212, 26258, 26304, 26350, 26396, 26442, 26488, 26534,
        26580, 26626, 26672, 26718, 26764, 26810, 26856, 26902,
        26947, 26993, 27039, 27085, 27131, 27176, 27222, 27268,
        27313, 27359, 27405, 27450, 27496, 27542, 27587, 27633,
        27678, 27724, 27770, 27815, 27861, 27906, 27952, 27997,
        28042, 28088, 28133, 28179, 28224, 28269, 28315, 28360,
        28405, 28451, 28496, 28541, 28586, 28632, 28677, 28722,
        28767, 28812, 28858, 28903, 28948, 28993, 29038, 29083,
        29128, 29173, 29218, 29263, 29308, 29353, 29398, 29443,
        29488, 29533, 29577, 29622, 29667, 29712, 29757, 29801,
        29846, 29891, 29936, 29980, 30025, 30070, 30114, 30159,
        30204, 30248, 30293, 30337, 30382, 30426, 30471, 30515,
        30560, 30604, 30649, 30693, 30738, 30782, 30826, 30871,
        30915, 30959, 31004, 31048, 31092, 31136, 31181, 31225,
        31269, 31313, 31357, 31402, 31446, 31490, 31534, 31578,
        31622, 31666, 31710, 31754, 31798, 31842, 31886, 31930,
        31974, 32017, 32061, 32105, 32149, 32193, 32236, 32280,
        32324, 32368, 32411, 32455, 32499, 32542, 32586, 32630,
        32673, 32717, 32760, 32804, 32847, 32891, 32934, 32978,
        33021, 33065, 33108, 33151, 33195, 33238, 33281, 33325,
        33368, 33411, 33454, 33498, 33541, 33584, 33627, 33670,
        33713, 33756, 33799, 33843, 33886, 33929, 33972, 34015,
        34057, 34100, 34143, 34186, 34229, 34272, 34315, 34358,
        34400, 34443, 34486, 34529, 34571, 34614, 34657, 34699,
        34742, 34785, 34827, 34870, 34912, 34955, 34997, 35040,
        35082, 35125, 35167, 35210, 35252, 35294, 35337, 35379,
        35421, 35464, 35506, 35548, 35590, 35633, 35675, 35717,
        35759, 35801, 35843, 35885, 35927, 35969, 36011, 36053,
        36095, 36137, 36179, 36221, 36263, 36305, 36347, 36388,
        36430, 36472, 36514, 36555, 36597, 36639, 36681, 36722,
        36764, 36805, 36847, 36889, 36930, 36972, 37013, 37055,
        37096, 37137, 37179, 37220, 37262, 37303, 37344, 37386,
        37427, 37468, 37509, 37551, 37592, 37633, 37674, 37715,
        37756, 37797, 37838, 37879, 37920, 37961, 38002, 38043,
        38084, 38125, 38166, 38207, 38248, 38288, 38329, 38370,
        38411, 38451, 38492, 38533, 38573, 38614, 38655, 38695,
        38736, 38776, 38817, 38857, 38898, 38938, 38979, 39019,
        39059, 39100, 39140, 39180, 39221, 39261, 39301, 39341,
        39382, 39422, 39462, 39502, 39542, 39582, 39622, 39662,
        39702, 39742, 39782, 39822, 39862, 39902, 39942, 39982,
        40021, 40061, 40101, 40141, 40180, 40220, 40260, 40300,
        40339, 40379, 40418, 40458, 40497, 40537, 40576, 40616,
        40655, 40695, 40734, 40773, 40813, 40852, 40891, 40931,
        40970, 41009, 41048, 41087, 41127, 41166, 41205, 41244,
        41283, 41322, 41361, 41400, 41439, 41478, 41517, 41556,
        41595, 41633, 41672, 41711, 41750, 41788, 41827, 41866,
        41904, 41943, 41982, 42020, 42059, 42097, 42136, 42174,
        42213, 42251, 42290, 42328, 42366, 42405, 42443, 42481,
        42520, 42558, 42596, 42634, 42672, 42711, 42749, 42787,
        42825, 42863, 42901, 42939, 42977, 43015, 43053, 43091,
        43128, 43166, 43204, 43242, 43280, 43317, 43355, 43393,
        43430, 43468, 43506, 43543, 43581, 43618, 43656, 43693,
        43731, 43768, 43806, 43843, 43880, 43918, 43955, 43992,
        44029, 44067, 44104, 44141, 44178, 44215, 44252, 44289,
        44326, 44363, 44400, 44437, 44474, 44511, 44548, 44585,
        44622, 44659, 44695, 44732, 44769, 44806, 44842, 44879,
        44915, 44952, 44989, 45025, 45062, 45098, 45135, 45171,
        45207, 45244, 45280, 45316, 45353, 45389, 45425, 45462,
        45498, 45534, 45570, 45606, 45642, 45678, 45714, 45750,
        45786, 45822, 45858, 45894, 45930, 45966, 46002, 46037,
        46073, 46109, 46145, 46180, 46216, 46252, 46287, 46323,
        46358, 46394, 46429, 46465, 46500, 46536, 46571, 46606,
        46642, 46677, 46712, 46747, 46783, 46818, 46853, 46888,
        46923, 46958, 46993, 47028, 47063, 47098, 47133, 47168,
        47203, 47238, 47273, 47308, 47342, 47377, 47412, 47446,
        47481, 47516, 47550, 47585, 47619, 47654, 47688, 47723,
        47757, 47792, 47826, 47860, 47895, 47929, 47963, 47998,
        48032, 48066, 48100, 48134, 48168, 48202, 48237, 48271,
        48305, 48338, 48372, 48406, 48440, 48474, 48508, 48542,
        48575, 48609, 48643, 48676, 48710, 48744, 48777, 48811,
        48844, 48878, 48911, 48945, 48978, 49012, 49045, 49078,
        49112, 49145, 49178, 49211, 49244, 49278, 49311, 49344,
        49377, 49410, 49443, 49476, 49509, 49542, 49575, 49608,
        49640, 49673, 49706, 49739, 49771, 49804, 49837, 49869,
        49902, 49935, 49967, 50000, 50032, 50065, 50097, 50129,
        50162, 50194, 50226, 50259, 50291, 50323, 50355, 50387,
        50420, 50452, 50484, 50516, 50548, 50580, 50612, 50644,
        50675, 50707, 50739, 50771, 50803, 50834, 50866, 50898,
        50929, 50961, 50993, 51024, 51056, 51087, 51119, 51150,
        51182, 51213, 51244, 51276, 51307, 51338, 51369, 51401,
        51432, 51463, 51494, 51525, 51556, 51587, 51618, 51649,
        51680, 51711, 51742, 51773, 51803, 51834, 51865, 51896,
        51926, 51957, 51988, 52018, 52049, 52079, 52110, 52140,
        52171, 52201, 52231, 52262, 52292, 52322, 52353, 52383,
        52413, 52443, 52473, 52503, 52534, 52564, 52594, 52624,
        52653, 52683, 52713, 52743, 52773, 52803, 52832, 52862,
        52892, 52922, 52951, 52981, 53010, 53040, 53069, 53099,
        53128, 53158, 53187, 53216, 53246, 53275, 53304, 53334,
        53363, 53392, 53421, 53450, 53479, 53508, 53537, 53566,
        53595, 53624, 53653, 53682, 53711, 53739, 53768, 53797,
        53826, 53854, 53883, 53911, 53940, 53969, 53997, 54026,
        54054, 54082, 54111, 54139, 54167, 54196, 54224, 54252,
        54280, 54308, 54337, 54365, 54393, 54421, 54449, 54477,
        54505, 54533, 54560, 54588, 54616, 54644, 54672, 54699,
        54727, 54755, 54782, 54810, 54837, 54865, 54892, 54920,
        54947, 54974, 55002, 55029, 55056, 55084, 55111, 55138,
        55165, 55192, 55219, 55246, 55274, 55300, 55327, 55354,
        55381, 55408, 55435, 55462, 55489, 55515, 55542, 55569,
        55595, 55622, 55648, 55675, 55701, 55728, 55754, 55781,
        55807, 55833, 55860, 55886, 55912, 55938, 55965, 55991,
        56017, 56043, 56069, 56095, 56121, 56147, 56173, 56199,
        56225, 56250, 56276, 56302, 56328, 56353, 56379, 56404,
        56430, 56456, 56481, 56507, 56532, 56557, 56583, 56608,
        56633, 56659, 56684, 56709, 56734, 56760, 56785, 56810,
        56835, 56860, 56885, 56910, 56935, 56959, 56984, 57009,
        57034, 57059, 57083, 57108, 57133, 57157, 57182, 57206,
        57231, 57255, 57280, 57304, 57329, 57353, 57377, 57402,
        57426, 57450, 57474, 57498, 57522, 57546, 57570, 57594,
        57618, 57642, 57666, 57690, 57714, 57738, 57762, 57785,
        57809, 57833, 57856, 57880, 57903, 57927, 57950, 57974,
        57997, 58021, 58044, 58067, 58091, 58114, 58137, 58160,
        58183, 58207, 58230, 58253, 58276, 58299, 58322, 58345,
        58367, 58390, 58413, 58436, 58459, 58481, 58504, 58527,
        58549, 58572, 58594, 58617, 58639, 58662, 58684, 58706,
        58729, 58751, 58773, 58795, 58818, 58840, 58862, 58884,
        58906, 58928, 58950, 58972, 58994, 59016, 59038, 59059,
        59081, 59103, 59125, 59146, 59168, 59190, 59211, 59233,
        59254, 59276, 59297, 59318, 59340, 59361, 59382, 59404,
        59425, 59446, 59467, 59488, 59509, 59530, 59551, 59572,
        59593, 59614, 59635, 59656, 59677, 59697, 59718, 59739,
        59759, 59780, 59801, 59821, 59842, 59862, 59883, 59903,
        59923, 59944, 59964, 59984, 60004, 60025, 60045, 60065,
        60085, 60105, 60125, 60145, 60165, 60185, 60205, 60225,
        60244, 60264, 60284, 60304, 60323, 60343, 60363, 60382,
        60402, 60421, 60441, 60460, 60479, 60499, 60518, 60537,
        60556, 60576, 60595, 60614, 60633, 60652, 60671, 60690,
        60709, 60728, 60747, 60766, 60785, 60803, 60822, 60841,
        60859, 60878, 60897, 60915, 60934, 60952, 60971, 60989,
        61007, 61026, 61044, 61062, 61081, 61099, 61117, 61135,
        61153, 61171, 61189, 61207, 61225, 61243, 61261, 61279,
        61297, 61314, 61332, 61350, 61367, 61385, 61403, 61420,
        61438, 61455, 61473, 61490, 61507, 61525, 61542, 61559,
        61577, 61594, 61611, 61628, 61645, 61662, 61679, 61696,
        61713, 61730, 61747, 61764, 61780, 61797, 61814, 61831,
        61847, 61864, 61880, 61897, 61913, 61930, 61946, 61963,
        61979, 61995, 62012, 62028, 62044, 62060, 62076, 62092,
        62108, 62125, 62141, 62156, 62172, 62188, 62204, 62220,
        62236, 62251, 62267, 62283, 62298, 62314, 62329, 62345,
        62360, 62376, 62391, 62407, 62422, 62437, 62453, 62468,
        62483, 62498, 62513, 62528, 62543, 62558, 62573, 62588,
        62603, 62618, 62633, 62648, 62662, 62677, 62692, 62706,
        62721, 62735, 62750, 62764, 62779, 62793, 62808, 62822,
        62836, 62850, 62865, 62879, 62893, 62907, 62921, 62935,
        62949, 62963, 62977, 62991, 63005, 63019, 63032, 63046,
        63060, 63074, 63087, 63101, 63114, 63128, 63141, 63155,
        63168, 63182, 63195, 63208, 63221, 63235, 63248, 63261,
        63274, 63287, 63300, 63313, 63326, 63339, 63352, 63365,
        63378, 63390, 63403, 63416, 63429, 63441, 63454, 63466,
        63479, 63491, 63504, 63516, 63528, 63541, 63553, 63565,
        63578, 63590, 63602, 63614, 63626, 63638, 63650, 63662,
        63674, 63686, 63698, 63709, 63721, 63733, 63745, 63756,
        63768, 63779, 63791, 63803, 63814, 63825, 63837, 63848,
        63859, 63871, 63882, 63893, 63904, 63915, 63927, 63938,
        63949, 63960, 63971, 63981, 63992, 64003, 64014, 64025,
        64035, 64046, 64057, 64067, 64078, 64088, 64099, 64109,
        64120, 64130, 64140, 64151, 64161, 64171, 64181, 64192,
        64202, 64212, 64222, 64232, 64242, 64252, 64261, 64271,
        64281, 64291, 64301, 64310, 64320, 64330, 64339, 64349,
        64358, 64368, 64377, 64387, 64396, 64405, 64414, 64424,
        64433, 64442, 64451, 64460, 64469, 64478, 64487, 64496,
        64505, 64514, 64523, 64532, 64540, 64549, 64558, 64566,
        64575, 64584, 64592, 64601, 64609, 64617, 64626, 64634,
        64642, 64651, 64659, 64667, 64675, 64683, 64691, 64699,
        64707, 64715, 64723, 64731, 64739, 64747, 64754, 64762,
        64770, 64777, 64785, 64793, 64800, 64808, 64815, 64822,
        64830, 64837, 64844, 64852, 64859, 64866, 64873, 64880,
        64887, 64895, 64902, 64908, 64915, 64922, 64929, 64936,
        64943, 64949, 64956, 64963, 64969, 64976, 64982, 64989,
        64995, 65002, 65008, 65015, 65021, 65027, 65033, 65040,
        65046, 65052, 65058, 65064, 65070, 65076, 65082, 65088,
        65094, 65099, 65105, 65111, 65117, 65122, 65128, 65133,
        65139, 65144, 65150, 65155, 65161, 65166, 65171, 65177,
        65182, 65187, 65192, 65197, 65202, 65207, 65212, 65217,
        65222, 65227, 65232, 65237, 65242, 65246, 65251, 65256,
        65260, 65265, 65270, 65274, 65279, 65283, 65287, 65292,
        65296, 65300, 65305, 65309, 65313, 65317, 65321, 65325,
        65329, 65333, 65337, 65341, 65345, 65349, 65352, 65356,
        65360, 65363, 65367, 65371, 65374, 65378, 65381, 65385,
        65388, 65391, 65395, 65398, 65401, 65404, 65408, 65411,
        65414, 65417, 65420, 65423, 65426, 65429, 65431, 65434,
        65437, 65440, 65442, 65445, 65448, 65450, 65453, 65455,
        65458, 65460, 65463, 65465, 65467, 65470, 65472, 65474,
        65476, 65478, 65480, 65482, 65484, 65486, 65488, 65490,
        65492, 65494, 65496, 65497, 65499, 65501, 65502, 65504,
        65505, 65507, 65508, 65510, 65511, 65513, 65514, 65515,
        65516, 65518, 65519, 65520, 65521, 65522, 65523, 65524,
        65525, 65526, 65527, 65527, 65528, 65529, 65530, 65530,
        65531, 65531, 65532, 65532, 65533, 65533, 65534, 65534,
        65534, 65535, 65535, 65535, 65535, 65535, 65535, 65535];
    arnOddSine : ARRAY[0..61] OF DINT := [ // places where the table of id Software is not symmetrical: place, value
        2268, 64600, 3015, 48304, 3212, 41088, 3324, 36556,
        3822, 13646, 4147, -2588, 4959, -40299, 5174, -48236,
        5176, -48304, 6722, -59189, 7140, -47307, 7170, -46251,
        7328, -40299, 7396, -37550, 7420, -36556, 7736, -22432,
        7947, -12217, 8077, -5747, 8140, -2588, 8262, 3542,
        8306, 5747, 8647, 22432, 8821, 30427, 8823, 30516,
        8963, 36556, 9055, 40299, 9259, 47861, 9325, 50064,
        9451, 53912, 9465, 54309, 10019, 64600];
    arnTangent : ARRAY[0..2047] OF DINT := [ // the tangent of 0 to 90 degrees
        25, 75, 125, 175, 226, 276, 326, 376,
        427, 477, 527, 578, 628, 678, 728, 779,
        829, 879, 929, 980, 1030, 1080, 1131, 1181,
        1231, 1281, 1332, 1382, 1432, 1483, 1533, 1583,
        1633, 1684, 1734, 1784, 1835, 1885, 1935, 1986,
        2036, 2086, 2137, 2187, 2237, 2288, 2338, 2388,
        2439, 2489, 2539, 2590, 2640, 2690, 2741, 2791,
        2841, 2892, 2942, 2992, 3043, 3093, 3144, 3194,
        3244, 3295, 3345, 3395, 3446, 3496, 3547, 3597,
        3648, 3698, 3748, 3799, 3849, 3900, 3950, 4001,
        4051, 4101, 4152, 4202, 4253, 4303, 4354, 4404,
        4455, 4505, 4556, 4606, 4657, 4707, 4758, 4808,
        4859, 4910, 4960, 5011, 5061, 5112, 5162, 5213,
        5264, 5314, 5365, 5415, 5466, 5517, 5567, 5618,
        5668, 5719, 5770, 5820, 5871, 5922, 5972, 6023,
        6074, 6124, 6175, 6226, 6277, 6327, 6378, 6429,
        6480, 6530, 6581, 6632, 6683, 6733, 6784, 6835,
        6886, 6937, 6988, 7038, 7089, 7140, 7191, 7242,
        7293, 7344, 7395, 7445, 7496, 7547, 7598, 7649,
        7700, 7751, 7802, 7853, 7904, 7955, 8006, 8057,
        8108, 8159, 8210, 8261, 8312, 8363, 8414, 8466,
        8517, 8568, 8619, 8670, 8721, 8772, 8824, 8875,
        8926, 8977, 9028, 9080, 9131, 9182, 9233, 9285,
        9336, 9387, 9438, 9490, 9541, 9592, 9644, 9695,
        9747, 9798, 9849, 9901, 9952, 10004, 10055, 10106,
        10158, 10209, 10261, 10312, 10364, 10415, 10467, 10519,
        10570, 10622, 10673, 10725, 10777, 10828, 10880, 10931,
        10983, 11035, 11086, 11138, 11190, 11242, 11293, 11345,
        11397, 11449, 11501, 11552, 11604, 11656, 11708, 11760,
        11812, 11864, 11916, 11967, 12019, 12071, 12123, 12175,
        12227, 12279, 12331, 12383, 12436, 12488, 12540, 12592,
        12644, 12696, 12748, 12800, 12853, 12905, 12957, 13009,
        13062, 13114, 13166, 13218, 13271, 13323, 13375, 13428,
        13480, 13533, 13585, 13637, 13690, 13742, 13795, 13847,
        13900, 13952, 14005, 14057, 14110, 14163, 14215, 14268,
        14321, 14373, 14426, 14479, 14531, 14584, 14637, 14690,
        14743, 14795, 14848, 14901, 14954, 15007, 15060, 15113,
        15166, 15219, 15272, 15325, 15378, 15431, 15484, 15537,
        15590, 15643, 15696, 15749, 15802, 15856, 15909, 15962,
        16015, 16069, 16122, 16175, 16229, 16282, 16335, 16389,
        16442, 16496, 16549, 16603, 16656, 16710, 16763, 16817,
        16870, 16924, 16977, 17031, 17085, 17138, 17192, 17246,
        17300, 17353, 17407, 17461, 17515, 17569, 17623, 17677,
        17731, 17784, 17838, 17892, 17946, 18001, 18055, 18109,
        18163, 18217, 18271, 18325, 18380, 18434, 18488, 18542,
        18597, 18651, 18705, 18760, 18814, 18868, 18923, 18977,
        19032, 19086, 19141, 19195, 19250, 19305, 19359, 19414,
        19469, 19523, 19578, 19633, 19688, 19742, 19797, 19852,
        19907, 19962, 20017, 20072, 20127, 20182, 20237, 20292,
        20347, 20402, 20457, 20513, 20568, 20623, 20678, 20734,
        20789, 20844, 20900, 20955, 21010, 21066, 21121, 21177,
        21232, 21288, 21343, 21399, 21455, 21510, 21566, 21622,
        21678, 21733, 21789, 21845, 21901, 21957, 22013, 22069,
        22125, 22181, 22237, 22293, 22349, 22405, 22461, 22517,
        22573, 22630, 22686, 22742, 22799, 22855, 22911, 22968,
        23024, 23081, 23137, 23194, 23250, 23307, 23364, 23420,
        23477, 23534, 23591, 23647, 23704, 23761, 23818, 23875,
        23932, 23989, 24046, 24103, 24160, 24217, 24274, 24331,
        24389, 24446, 24503, 24560, 24618, 24675, 24732, 24790,
        24847, 24905, 24962, 25020, 25078, 25135, 25193, 25251,
        25308, 25366, 25424, 25482, 25540, 25598, 25656, 25714,
        25772, 25830, 25888, 25946, 26004, 26062, 26120, 26179,
        26237, 26295, 26354, 26412, 26471, 26529, 26588, 26646,
        26705, 26763, 26822, 26881, 26940, 26998, 27057, 27116,
        27175, 27234, 27293, 27352, 27411, 27470, 27529, 27588,
        27647, 27707, 27766, 27825, 27884, 27944, 28003, 28063,
        28122, 28182, 28241, 28301, 28361, 28420, 28480, 28540,
        28600, 28660, 28719, 28779, 28839, 28899, 28959, 29020,
        29080, 29140, 29200, 29260, 29321, 29381, 29441, 29502,
        29562, 29623, 29683, 29744, 29805, 29865, 29926, 29987,
        30048, 30108, 30169, 30230, 30291, 30352, 30413, 30474,
        30536, 30597, 30658, 30719, 30781, 30842, 30904, 30965,
        31026, 31088, 31150, 31211, 31273, 31335, 31396, 31458,
        31520, 31582, 31644, 31706, 31768, 31830, 31892, 31955,
        32017, 32079, 32141, 32204, 32266, 32329, 32391, 32454,
        32516, 32579, 32642, 32705, 32767, 32830, 32893, 32956,
        33019, 33082, 33145, 33208, 33272, 33335, 33398, 33461,
        33525, 33588, 33652, 33715, 33779, 33843, 33906, 33970,
        34034, 34098, 34162, 34225, 34289, 34354, 34418, 34482,
        34546, 34610, 34675, 34739, 34803, 34868, 34932, 34997,
        35062, 35126, 35191, 35256, 35321, 35385, 35450, 35515,
        35580, 35646, 35711, 35776, 35841, 35907, 35972, 36037,
        36103, 36168, 36234, 36300, 36365, 36431, 36497, 36563,
        36629, 36695, 36761, 36827, 36893, 36959, 37026, 37092,
        37158, 37225, 37291, 37358, 37425, 37491, 37558, 37625,
        37692, 37759, 37826, 37893, 37960, 38027, 38094, 38161,
        38229, 38296, 38364, 38431, 38499, 38566, 38634, 38702,
        38770, 38837, 38905, 38973, 39042, 39110, 39178, 39246,
        39314, 39383, 39451, 39520, 39588, 39657, 39726, 39794,
        39863, 39932, 40001, 40070, 40139, 40208, 40278, 40347,
        40416, 40486, 40555, 40625, 40694, 40764, 40834, 40904,
        40973, 41043, 41113, 41184, 41254, 41324, 41394, 41465,
        41535, 41605, 41676, 41747, 41817, 41888, 41959, 42030,
        42101, 42172, 42243, 42314, 42385, 42457, 42528, 42600,
        42671, 42743, 42814, 42886, 42958, 43030, 43102, 43174,
        43246, 43318, 43390, 43463, 43535, 43608, 43680, 43753,
        43826, 43898, 43971, 44044, 44117, 44190, 44263, 44337,
        44410, 44483, 44557, 44630, 44704, 44778, 44851, 44925,
        44999, 45073, 45147, 45221, 45296, 45370, 45444, 45519,
        45593, 45668, 45743, 45818, 45892, 45967, 46042, 46118,
        46193, 46268, 46343, 46419, 46494, 46570, 46646, 46721,
        46797, 46873, 46949, 47025, 47102, 47178, 47254, 47331,
        47407, 47484, 47560, 47637, 47714, 47791, 47868, 47945,
        48022, 48100, 48177, 48255, 48332, 48410, 48488, 48565,
        48643, 48721, 48799, 48878, 48956, 49034, 49113, 49191,
        49270, 49349, 49427, 49506, 49585, 49664, 49744, 49823,
        49902, 49982, 50061, 50141, 50221, 50300, 50380, 50460,
        50540, 50621, 50701, 50781, 50862, 50942, 51023, 51104,
        51185, 51266, 51347, 51428, 51509, 51591, 51672, 51754,
        51835, 51917, 51999, 52081, 52163, 52245, 52327, 52410,
        52492, 52575, 52657, 52740, 52823, 52906, 52989, 53072,
        53156, 53239, 53322, 53406, 53490, 53574, 53657, 53741,
        53826, 53910, 53994, 54079, 54163, 54248, 54333, 54417,
        54502, 54587, 54673, 54758, 54843, 54929, 55015, 55100,
        55186, 55272, 55358, 55444, 55531, 55617, 55704, 55790,
        55877, 55964, 56051, 56138, 56225, 56312, 56400, 56487,
        56575, 56663, 56751, 56839, 56927, 57015, 57104, 57192,
        57281, 57369, 57458, 57547, 57636, 57725, 57815, 57904,
        57994, 58083, 58173, 58263, 58353, 58443, 58534, 58624,
        58715, 58805, 58896, 58987, 59078, 59169, 59261, 59352,
        59444, 59535, 59627, 59719, 59811, 59903, 59996, 60088,
        60181, 60273, 60366, 60459, 60552, 60646, 60739, 60833,
        60926, 61020, 61114, 61208, 61302, 61396, 61491, 61585,
        61680, 61775, 61870, 61965, 62060, 62156, 62251, 62347,
        62443, 62539, 62635, 62731, 62828, 62924, 63021, 63118,
        63215, 63312, 63409, 63506, 63604, 63702, 63799, 63897,
        63996, 64094, 64192, 64291, 64389, 64488, 64587, 64687,
        64786, 64885, 64985, 65085, 65185, 65285, 65385, 65485,
        65586, 65686, 65787, 65888, 65989, 66091, 66192, 66294,
        66396, 66498, 66600, 66702, 66804, 66907, 67010, 67113,
        67216, 67319, 67422, 67526, 67629, 67733, 67837, 67942,
        68046, 68151, 68255, 68360, 68465, 68570, 68676, 68781,
        68887, 68993, 69099, 69205, 69312, 69418, 69525, 69632,
        69739, 69846, 69954, 70061, 70169, 70277, 70385, 70494,
        70602, 70711, 70820, 70929, 71038, 71147, 71257, 71367,
        71477, 71587, 71697, 71808, 71918, 72029, 72140, 72252,
        72363, 72475, 72587, 72699, 72811, 72923, 73036, 73149,
        73262, 73375, 73488, 73602, 73715, 73829, 73944, 74058,
        74172, 74287, 74402, 74517, 74633, 74748, 74864, 74980,
        75096, 75213, 75329, 75446, 75563, 75680, 75797, 75915,
        76033, 76151, 76269, 76388, 76506, 76625, 76744, 76864,
        76983, 77103, 77223, 77343, 77463, 77584, 77705, 77826,
        77947, 78068, 78190, 78312, 78434, 78557, 78679, 78802,
        78925, 79048, 79172, 79296, 79420, 79544, 79668, 79793,
        79918, 80043, 80168, 80294, 80420, 80546, 80672, 80799,
        80925, 81053, 81180, 81307, 81435, 81563, 81691, 81820,
        81949, 82078, 82207, 82336, 82466, 82596, 82726, 82857,
        82987, 83118, 83250, 83381, 83513, 83645, 83777, 83910,
        84043, 84176, 84309, 84443, 84576, 84710, 84845, 84980,
        85114, 85250, 85385, 85521, 85657, 85793, 85930, 86066,
        86204, 86341, 86479, 86616, 86755, 86893, 87032, 87171,
        87310, 87450, 87590, 87730, 87871, 88011, 88152, 88294,
        88435, 88577, 88720, 88862, 89005, 89148, 89292, 89435,
        89579, 89724, 89868, 90013, 90158, 90304, 90450, 90596,
        90742, 90889, 91036, 91184, 91332, 91480, 91628, 91777,
        91926, 92075, 92225, 92375, 92525, 92675, 92826, 92978,
        93129, 93281, 93434, 93586, 93739, 93892, 94046, 94200,
        94354, 94509, 94664, 94819, 94975, 95131, 95287, 95444,
        95601, 95758, 95916, 96074, 96233, 96391, 96551, 96710,
        96870, 97030, 97191, 97352, 97513, 97675, 97837, 98000,
        98163, 98326, 98489, 98653, 98818, 98982, 99148, 99313,
        99479, 99645, 99812, 99979, 100146, 100314, 100482, 100651,
        100820, 100990, 101159, 101330, 101500, 101671, 101843, 102015,
        102187, 102360, 102533, 102706, 102880, 103054, 103229, 103404,
        103580, 103756, 103933, 104109, 104287, 104465, 104643, 104821,
        105000, 105180, 105360, 105540, 105721, 105902, 106084, 106266,
        106449, 106632, 106816, 107000, 107184, 107369, 107555, 107741,
        107927, 108114, 108301, 108489, 108677, 108866, 109055, 109245,
        109435, 109626, 109817, 110008, 110200, 110393, 110586, 110780,
        110974, 111169, 111364, 111560, 111756, 111952, 112150, 112347,
        112546, 112744, 112944, 113143, 113344, 113545, 113746, 113948,
        114151, 114354, 114557, 114761, 114966, 115171, 115377, 115583,
        115790, 115998, 116206, 116414, 116623, 116833, 117044, 117254,
        117466, 117678, 117891, 118104, 118318, 118532, 118747, 118963,
        119179, 119396, 119613, 119831, 120050, 120269, 120489, 120709,
        120930, 121152, 121374, 121597, 121821, 122045, 122270, 122496,
        122722, 122949, 123176, 123404, 123633, 123863, 124093, 124324,
        124555, 124787, 125020, 125254, 125488, 125723, 125959, 126195,
        126432, 126669, 126908, 127147, 127387, 127627, 127869, 128111,
        128353, 128597, 128841, 129086, 129332, 129578, 129825, 130073,
        130322, 130571, 130821, 131072, 131324, 131576, 131830, 132084,
        132339, 132594, 132851, 133108, 133366, 133625, 133884, 134145,
        134406, 134668, 134931, 135195, 135459, 135725, 135991, 136258,
        136526, 136795, 137065, 137335, 137607, 137879, 138152, 138426,
        138701, 138977, 139254, 139532, 139810, 140090, 140370, 140651,
        140934, 141217, 141501, 141786, 142072, 142359, 142647, 142936,
        143226, 143517, 143808, 144101, 144395, 144690, 144986, 145282,
        145580, 145879, 146179, 146480, 146782, 147084, 147388, 147693,
        148000, 148307, 148615, 148924, 149235, 149546, 149859, 150172,
        150487, 150803, 151120, 151438, 151757, 152077, 152399, 152722,
        153045, 153370, 153697, 154024, 154352, 154682, 155013, 155345,
        155678, 156013, 156349, 156686, 157024, 157363, 157704, 158046,
        158389, 158734, 159079, 159427, 159775, 160125, 160476, 160828,
        161182, 161537, 161893, 162251, 162610, 162970, 163332, 163695,
        164060, 164426, 164793, 165162, 165532, 165904, 166277, 166651,
        167027, 167405, 167784, 168164, 168546, 168930, 169315, 169701,
        170089, 170479, 170870, 171263, 171657, 172053, 172451, 172850,
        173251, 173653, 174057, 174463, 174870, 175279, 175690, 176102,
        176516, 176932, 177349, 177769, 178190, 178612, 179037, 179463,
        179891, 180321, 180753, 181186, 181622, 182059, 182498, 182939,
        183382, 183827, 184274, 184722, 185173, 185625, 186080, 186536,
        186995, 187455, 187918, 188382, 188849, 189318, 189789, 190261,
        190736, 191213, 191693, 192174, 192658, 193143, 193631, 194122,
        194614, 195109, 195606, 196105, 196606, 197110, 197616, 198125,
        198636, 199149, 199664, 200182, 200703, 201226, 201751, 202279,
        202809, 203342, 203878, 204416, 204956, 205500, 206045, 206594,
        207145, 207699, 208255, 208815, 209376, 209941, 210509, 211079,
        211652, 212228, 212807, 213389, 213973, 214561, 215151, 215745,
        216341, 216941, 217544, 218149, 218758, 219370, 219985, 220603,
        221225, 221849, 222477, 223108, 223743, 224381, 225022, 225666,
        226314, 226966, 227621, 228279, 228941, 229606, 230275, 230948,
        231624, 232304, 232988, 233676, 234367, 235062, 235761, 236463,
        237170, 237881, 238595, 239314, 240036, 240763, 241493, 242228,
        242967, 243711, 244458, 245210, 245966, 246727, 247492, 248261,
        249035, 249813, 250596, 251384, 252176, 252973, 253774, 254581,
        255392, 256208, 257029, 257855, 258686, 259522, 260363, 261209,
        262060, 262917, 263779, 264646, 265519, 266397, 267280, 268169,
        269064, 269965, 270871, 271782, 272700, 273624, 274553, 275489,
        276430, 277378, 278332, 279292, 280258, 281231, 282210, 283195,
        284188, 285186, 286192, 287204, 288223, 289249, 290282, 291322,
        292369, 293423, 294485, 295554, 296630, 297714, 298805, 299904,
        301011, 302126, 303248, 304379, 305517, 306664, 307819, 308983,
        310154, 311335, 312524, 313721, 314928, 316143, 317368, 318601,
        319844, 321097, 322358, 323629, 324910, 326201, 327502, 328812,
        330133, 331464, 332805, 334157, 335519, 336892, 338276, 339671,
        341078, 342495, 343924, 345364, 346816, 348280, 349756, 351244,
        352744, 354257, 355783, 357321, 358872, 360436, 362013, 363604,
        365208, 366826, 368459, 370105, 371765, 373440, 375130, 376835,
        378555, 380290, 382040, 383807, 385589, 387387, 389202, 391034,
        392882, 394747, 396630, 398530, 400448, 402384, 404338, 406311,
        408303, 410314, 412344, 414395, 416465, 418555, 420666, 422798,
        424951, 427125, 429321, 431540, 433781, 436045, 438332, 440643,
        442978, 445337, 447720, 450129, 452564, 455024, 457511, 460024,
        462565, 465133, 467730, 470355, 473009, 475692, 478406, 481150,
        483925, 486732, 489571, 492443, 495348, 498287, 501261, 504269,
        507313, 510394, 513512, 516667, 519861, 523094, 526366, 529680,
        533034, 536431, 539870, 543354, 546881, 550455, 554074, 557741,
        561456, 565221, 569035, 572901, 576818, 580789, 584815, 588896,
        593033, 597229, 601483, 605798, 610174, 614613, 619117, 623686,
        628323, 633028, 637803, 642651, 647572, 652568, 657640, 662792,
        668024, 673338, 678737, 684223, 689797, 695462, 701219, 707072,
        713023, 719074, 725227, 731486, 737853, 744331, 750922, 757631,
        764460, 771411, 778490, 785699, 793041, 800521, 808143, 815910,
        823827, 831898, 840127, 848520, 857081, 865817, 874730, 883829,
        893117, 902602, 912289, 922186, 932298, 942633, 953199, 964003,
        975054, 986361, 997931, 1009774, 1021901, 1034322, 1047046, 1060087,
        1073455, 1087164, 1101225, 1115654, 1130465, 1145673, 1161294, 1177345,
        1193846, 1210813, 1228269, 1246234, 1264730, 1283783, 1303416, 1323658,
        1344537, 1366084, 1388330, 1411312, 1435065, 1459630, 1485049, 1511367,
        1538632, 1566898, 1596220, 1626658, 1658278, 1691149, 1725348, 1760956,
        1798063, 1836758, 1877161, 1919378, 1963536, 2009771, 2058233, 2109087,
        2162516, 2218719, 2277919, 2340362, 2406322, 2476104, 2550052, 2628549,
        2712030, 2800983, 2895966, 2997613, 3106651, 3223918, 3350381, 3487165,
        3635590, 3797206, 3973855, 4167737, 4381502, 4618375, 4882318, 5178251,
        5512368, 5892567, 6329090, 6835455, 7429880, 8137527, 8994149, 10052327,
        11392683, 13145455, 15535599, 18988036, 24413316, 34178904, 56965752, 170910304];
    arTantoangle : ARRAY[0..2048] OF DWORD := [ // the angle of 0/2048 to 2048/2048
        0, 333772, 667544, 1001315, 1335086, 1668857, 2002626, 2336395,
        2670163, 3003929, 3337694, 3671457, 4005219, 4338979, 4672736, 5006492,
        5340245, 5673995, 6007743, 6341488, 6675230, 7008968, 7342704, 7676435,
        8010164, 8343888, 8677609, 9011325, 9345037, 9678744, 10012447, 10346145,
        10679838, 11013526, 11347209, 11680887, 12014558, 12348225, 12681885, 13015539,
        13349187, 13682829, 14016464, 14350092, 14683714, 15017328, 15350936, 15684536,
        16018129, 16351714, 16685291, 17018860, 17352422, 17685974, 18019518, 18353054,
        18686582, 19020100, 19353610, 19687110, 20020600, 20354080, 20687552, 21021014,
        21354466, 21687906, 22021338, 22354758, 22688168, 23021568, 23354956, 23688332,
        24021698, 24355052, 24688396, 25021726, 25355046, 25688352, 26021648, 26354930,
        26688200, 27021456, 27354702, 27687932, 28021150, 28354356, 28687548, 29020724,
        29353888, 29687038, 30020174, 30353296, 30686404, 31019496, 31352574, 31685636,
        32018684, 32351718, 32684734, 33017736, 33350722, 33683692, 34016648, 34349584,
        34682508, 35015412, 35348300, 35681172, 36014028, 36346868, 36679688, 37012492,
        37345276, 37678044, 38010792, 38343524, 38676240, 39008936, 39341612, 39674272,
        40006912, 40339532, 40672132, 41004716, 41337276, 41669820, 42002344, 42334848,
        42667332, 42999796, 43332236, 43664660, 43997060, 44329444, 44661800, 44994140,
        45326456, 45658752, 45991028, 46323280, 46655512, 46987720, 47319908, 47652072,
        47984212, 48316332, 48648428, 48980500, 49312548, 49644576, 49976580, 50308556,
        50640512, 50972444, 51304352, 51636236, 51968096, 52299928, 52631740, 52963524,
        53295284, 53627020, 53958728, 54290412, 54622068, 54953704, 55285308, 55616888,
        55948444, 56279972, 56611472, 56942948, 57274396, 57605816, 57937212, 58268576,
        58599916, 58931228, 59262512, 59593768, 59924992, 60256192, 60587364, 60918508,
        61249620, 61580704, 61911760, 62242788, 62573788, 62904756, 63235692, 63566604,
        63897480, 64228332, 64559148, 64889940, 65220696, 65551424, 65882120, 66212788,
        66543420, 66874024, 67204600, 67535136, 67865648, 68196120, 68526568, 68856984,
        69187360, 69517712, 69848024, 70178304, 70508560, 70838776, 71168960, 71499112,
        71829224, 72159312, 72489360, 72819376, 73149360, 73479304, 73809216, 74139096,
        74468936, 74798744, 75128520, 75458264, 75787968, 76117632, 76447264, 76776864,
        77106424, 77435952, 77765440, 78094888, 78424304, 78753688, 79083032, 79412336,
        79741608, 80070840, 80400032, 80729192, 81058312, 81387392, 81716432, 82045440,
        82374408, 82703336, 83032224, 83361080, 83689896, 84018664, 84347400, 84676096,
        85004760, 85333376, 85661952, 85990488, 86318984, 86647448, 86975864, 87304240,
        87632576, 87960872, 88289128, 88617344, 88945520, 89273648, 89601736, 89929792,
        90257792, 90585760, 90913688, 91241568, 91569408, 91897200, 92224960, 92552672,
        92880336, 93207968, 93535552, 93863088, 94190584, 94518040, 94845448, 95172816,
        95500136, 95827416, 96154648, 96481832, 96808976, 97136080, 97463136, 97790144,
        98117112, 98444032, 98770904, 99097736, 99424520, 99751256, 100077944, 100404592,
        100731192, 101057744, 101384248, 101710712, 102037128, 102363488, 102689808, 103016080,
        103342312, 103668488, 103994616, 104320696, 104646736, 104972720, 105298656, 105624552,
        105950392, 106276184, 106601928, 106927624, 107253272, 107578872, 107904416, 108229920,
        108555368, 108880768, 109206120, 109531416, 109856664, 110181872, 110507016, 110832120,
        111157168, 111482168, 111807112, 112132008, 112456856, 112781648, 113106392, 113431080,
        113755720, 114080312, 114404848, 114729328, 115053760, 115378136, 115702464, 116026744,
        116350960, 116675128, 116999248, 117323312, 117647320, 117971272, 118295176, 118619024,
        118942816, 119266560, 119590248, 119913880, 120237456, 120560984, 120884456, 121207864,
        121531224, 121854528, 122177784, 122500976, 122824112, 123147200, 123470224, 123793200,
        124116120, 124438976, 124761784, 125084528, 125407224, 125729856, 126052432, 126374960,
        126697424, 127019832, 127342184, 127664472, 127986712, 128308888, 128631008, 128953072,
        129275080, 129597024, 129918912, 130240744, 130562520, 130884232, 131205888, 131527480,
        131849016, 132170496, 132491912, 132813272, 133134576, 133455816, 133776992, 134098120,
        134419184, 134740176, 135061120, 135382000, 135702816, 136023584, 136344272, 136664912,
        136985488, 137306016, 137626464, 137946864, 138267184, 138587456, 138907664, 139227808,
        139547904, 139867920, 140187888, 140507776, 140827616, 141147392, 141467104, 141786752,
        142106336, 142425856, 142745312, 143064720, 143384048, 143703312, 144022512, 144341664,
        144660736, 144979744, 145298704, 145617584, 145936400, 146255168, 146573856, 146892480,
        147211040, 147529536, 147847968, 148166336, 148484640, 148802880, 149121056, 149439152,
        149757200, 150075168, 150393072, 150710912, 151028688, 151346400, 151664048, 151981616,
        152299136, 152616576, 152933952, 153251264, 153568496, 153885680, 154202784, 154519824,
        154836784, 155153696, 155470528, 155787296, 156104000, 156420624, 156737200, 157053696,
        157370112, 157686480, 158002768, 158318976, 158635136, 158951216, 159267232, 159583168,
        159899040, 160214848, 160530592, 160846256, 161161840, 161477376, 161792832, 162108208,
        162423520, 162738768, 163053952, 163369040, 163684080, 163999040, 164313936, 164628752,
        164943504, 165258176, 165572784, 165887312, 166201776, 166516160, 166830480, 167144736,
        167458912, 167773008, 168087040, 168400992, 168714880, 169028688, 169342432, 169656096,
        169969696, 170283216, 170596672, 170910032, 171223344, 171536576, 171849728, 172162800,
        172475808, 172788736, 173101600, 173414384, 173727104, 174039728, 174352288, 174664784,
        174977200, 175289536, 175601792, 175913984, 176226096, 176538144, 176850096, 177161984,
        177473792, 177785536, 178097200, 178408784, 178720288, 179031728, 179343088, 179654368,
        179965568, 180276704, 180587744, 180898720, 181209616, 181520448, 181831184, 182141856,
        182452448, 182762960, 183073408, 183383760, 183694048, 184004240, 184314368, 184624416,
        184934400, 185244288, 185554096, 185863840, 186173504, 186483072, 186792576, 187102000,
        187411344, 187720608, 188029808, 188338912, 188647936, 188956896, 189265760, 189574560,
        189883264, 190191904, 190500448, 190808928, 191117312, 191425632, 191733872, 192042016,
        192350096, 192658096, 192966000, 193273840, 193581584, 193889264, 194196848, 194504352,
        194811792, 195119136, 195426400, 195733584, 196040688, 196347712, 196654656, 196961520,
        197268304, 197574992, 197881616, 198188144, 198494592, 198800960, 199107248, 199413456,
        199719584, 200025616, 200331584, 200637456, 200943248, 201248960, 201554576, 201860128,
        202165584, 202470960, 202776256, 203081456, 203386592, 203691632, 203996592, 204301472,
        204606256, 204910976, 205215600, 205520144, 205824592, 206128960, 206433248, 206737456,
        207041584, 207345616, 207649568, 207953424, 208257216, 208560912, 208864512, 209168048,
        209471488, 209774832, 210078112, 210381296, 210684384, 210987408, 211290336, 211593184,
        211895936, 212198608, 212501184, 212803680, 213106096, 213408432, 213710672, 214012816,
        214314880, 214616864, 214918768, 215220576, 215522288, 215823920, 216125472, 216426928,
        216728304, 217029584, 217330784, 217631904, 217932928, 218233856, 218534704, 218835472,
        219136144, 219436720, 219737216, 220037632, 220337952, 220638192, 220938336, 221238384,
        221538352, 221838240, 222138032, 222437728, 222737344, 223036880, 223336304, 223635664,
        223934912, 224234096, 224533168, 224832160, 225131072, 225429872, 225728608, 226027232,
        226325776, 226624240, 226922608, 227220880, 227519056, 227817152, 228115168, 228413088,
        228710912, 229008640, 229306288, 229603840, 229901312, 230198688, 230495968, 230793152,
        231090256, 231387280, 231684192, 231981024, 232277760, 232574416, 232870960, 233167440,
        233463808, 233760096, 234056288, 234352384, 234648384, 234944304, 235240128, 235535872,
        235831504, 236127056, 236422512, 236717888, 237013152, 237308336, 237603424, 237898416,
        238193328, 238488144, 238782864, 239077488, 239372016, 239666464, 239960816, 240255072,
        240549232, 240843312, 241137280, 241431168, 241724960, 242018656, 242312256, 242605776,
        242899200, 243192512, 243485744, 243778896, 244071936, 244364880, 244657744, 244950496,
        245243168, 245535744, 245828224, 246120608, 246412912, 246705104, 246997216, 247289216,
        247581136, 247872960, 248164688, 248456320, 248747856, 249039296, 249330640, 249621904,
        249913056, 250204128, 250495088, 250785968, 251076736, 251367424, 251658016, 251948512,
        252238912, 252529200, 252819408, 253109520, 253399536, 253689456, 253979280, 254269008,
        254558640, 254848176, 255137632, 255426976, 255716224, 256005376, 256294432, 256583392,
        256872256, 257161024, 257449696, 257738272, 258026752, 258315136, 258603424, 258891600,
        259179696, 259467696, 259755600, 260043392, 260331104, 260618704, 260906224, 261193632,
        261480960, 261768176, 262055296, 262342320, 262629248, 262916080, 263202816, 263489456,
        263776000, 264062432, 264348784, 264635024, 264921168, 265207216, 265493168, 265779024,
        266064784, 266350448, 266636000, 266921472, 267206832, 267492096, 267777264, 268062336,
        268347312, 268632192, 268916960, 269201632, 269486208, 269770688, 270055072, 270339360,
        270623552, 270907616, 271191616, 271475488, 271759296, 272042976, 272326560, 272610048,
        272893440, 273176736, 273459936, 273743040, 274026048, 274308928, 274591744, 274874432,
        275157024, 275439520, 275721920, 276004224, 276286432, 276568512, 276850528, 277132416,
        277414240, 277695936, 277977536, 278259040, 278540448, 278821728, 279102944, 279384032,
        279665056, 279945952, 280226752, 280507456, 280788064, 281068544, 281348960, 281629248,
        281909472, 282189568, 282469568, 282749440, 283029248, 283308960, 283588544, 283868032,
        284147424, 284426720, 284705920, 284985024, 285264000, 285542912, 285821696, 286100384,
        286378976, 286657440, 286935840, 287214112, 287492320, 287770400, 288048384, 288326240,
        288604032, 288881696, 289159264, 289436768, 289714112, 289991392, 290268576, 290545632,
        290822592, 291099456, 291376224, 291652896, 291929440, 292205888, 292482272, 292758528,
        293034656, 293310720, 293586656, 293862496, 294138240, 294413888, 294689440, 294964864,
        295240192, 295515424, 295790560, 296065600, 296340512, 296615360, 296890080, 297164704,
        297439200, 297713632, 297987936, 298262144, 298536256, 298810240, 299084160, 299357952,
        299631648, 299905248, 300178720, 300452128, 300725408, 300998592, 301271680, 301544640,
        301817536, 302090304, 302362976, 302635520, 302908000, 303180352, 303452608, 303724768,
        303996800, 304268768, 304540608, 304812320, 305083968, 305355520, 305626944, 305898272,
        306169472, 306440608, 306711616, 306982528, 307253344, 307524064, 307794656, 308065152,
        308335552, 308605856, 308876032, 309146112, 309416096, 309685984, 309955744, 310225408,
        310494976, 310764448, 311033824, 311303072, 311572224, 311841280, 312110208, 312379040,
        312647776, 312916416, 313184960, 313453376, 313721696, 313989920, 314258016, 314526016,
        314793920, 315061728, 315329408, 315597024, 315864512, 316131872, 316399168, 316666336,
        316933408, 317200384, 317467232, 317733984, 318000640, 318267200, 318533632, 318799968,
        319066208, 319332352, 319598368, 319864288, 320130112, 320395808, 320661408, 320926912,
        321192320, 321457632, 321722816, 321987904, 322252864, 322517760, 322782528, 323047200,
        323311744, 323576192, 323840544, 324104800, 324368928, 324632992, 324896928, 325160736,
        325424448, 325688096, 325951584, 326215008, 326478304, 326741504, 327004608, 327267584,
        327530464, 327793248, 328055904, 328318496, 328580960, 328843296, 329105568, 329367712,
        329629760, 329891680, 330153536, 330415264, 330676864, 330938400, 331199808, 331461120,
        331722304, 331983392, 332244384, 332505280, 332766048, 333026752, 333287296, 333547776,
        333808128, 334068384, 334328544, 334588576, 334848512, 335108352, 335368064, 335627712,
        335887200, 336146624, 336405920, 336665120, 336924224, 337183200, 337442112, 337700864,
        337959552, 338218112, 338476576, 338734944, 338993184, 339251328, 339509376, 339767296,
        340025120, 340282848, 340540480, 340797984, 341055392, 341312704, 341569888, 341826976,
        342083968, 342340832, 342597600, 342854272, 343110848, 343367296, 343623648, 343879904,
        344136032, 344392064, 344648000, 344903808, 345159520, 345415136, 345670656, 345926048,
        346181344, 346436512, 346691616, 346946592, 347201440, 347456224, 347710880, 347965440,
        348219872, 348474208, 348728448, 348982592, 349236608, 349490528, 349744320, 349998048,
        350251648, 350505152, 350758528, 351011808, 351264992, 351518048, 351771040, 352023872,
        352276640, 352529280, 352781824, 353034272, 353286592, 353538816, 353790944, 354042944,
        354294880, 354546656, 354798368, 355049952, 355301440, 355552800, 355804096, 356055264,
        356306304, 356557280, 356808128, 357058848, 357309504, 357560032, 357810464, 358060768,
        358311008, 358561088, 358811104, 359060992, 359310784, 359560480, 359810048, 360059520,
        360308896, 360558144, 360807296, 361056352, 361305312, 361554144, 361802880, 362051488,
        362300032, 362548448, 362796736, 363044960, 363293056, 363541024, 363788928, 364036704,
        364284384, 364531936, 364779392, 365026752, 365274016, 365521152, 365768192, 366015136,
        366261952, 366508672, 366755296, 367001792, 367248192, 367494496, 367740704, 367986784,
        368232768, 368478656, 368724416, 368970080, 369215648, 369461088, 369706432, 369951680,
        370196800, 370441824, 370686752, 370931584, 371176288, 371420896, 371665408, 371909792,
        372154080, 372398272, 372642336, 372886304, 373130176, 373373952, 373617600, 373861152,
        374104608, 374347936, 374591168, 374834304, 375077312, 375320224, 375563040, 375805760,
        376048352, 376290848, 376533248, 376775520, 377017696, 377259776, 377501728, 377743584,
        377985344, 378227008, 378468544, 378709984, 378951328, 379192544, 379433664, 379674688,
        379915584, 380156416, 380397088, 380637696, 380878176, 381118560, 381358848, 381599040,
        381839104, 382079072, 382318912, 382558656, 382798304, 383037856, 383277280, 383516640,
        383755840, 383994976, 384233984, 384472896, 384711712, 384950400, 385188992, 385427488,
        385665888, 385904160, 386142336, 386380384, 386618368, 386856224, 387093984, 387331616,
        387569152, 387806592, 388043936, 388281152, 388518272, 388755296, 388992224, 389229024,
        389465728, 389702336, 389938816, 390175200, 390411488, 390647680, 390883744, 391119712,
        391355584, 391591328, 391826976, 392062528, 392297984, 392533312, 392768544, 393003680,
        393238720, 393473632, 393708448, 393943168, 394177760, 394412256, 394646656, 394880960,
        395115136, 395349216, 395583200, 395817088, 396050848, 396284512, 396518080, 396751520,
        396984864, 397218112, 397451264, 397684288, 397917248, 398150080, 398382784, 398615424,
        398847936, 399080320, 399312640, 399544832, 399776928, 400008928, 400240832, 400472608,
        400704288, 400935872, 401167328, 401398720, 401629984, 401861120, 402092192, 402323136,
        402553984, 402784736, 403015360, 403245888, 403476320, 403706656, 403936896, 404167008,
        404397024, 404626944, 404856736, 405086432, 405316032, 405545536, 405774912, 406004224,
        406233408, 406462464, 406691456, 406920320, 407149088, 407377760, 407606336, 407834784,
        408063136, 408291392, 408519520, 408747584, 408975520, 409203360, 409431072, 409658720,
        409886240, 410113664, 410340992, 410568192, 410795296, 411022304, 411249216, 411476032,
        411702720, 411929312, 412155808, 412382176, 412608480, 412834656, 413060736, 413286720,
        413512576, 413738336, 413964000, 414189568, 414415040, 414640384, 414865632, 415090784,
        415315840, 415540800, 415765632, 415990368, 416215008, 416439552, 416663968, 416888288,
        417112512, 417336640, 417560672, 417784576, 418008384, 418232096, 418455712, 418679200,
        418902624, 419125920, 419349120, 419572192, 419795200, 420018080, 420240864, 420463552,
        420686144, 420908608, 421130976, 421353280, 421575424, 421797504, 422019488, 422241344,
        422463104, 422684768, 422906336, 423127776, 423349120, 423570400, 423791520, 424012576,
        424233536, 424454368, 424675104, 424895744, 425116288, 425336736, 425557056, 425777280,
        425997408, 426217440, 426437376, 426657184, 426876928, 427096544, 427316064, 427535488,
        427754784, 427974016, 428193120, 428412128, 428631040, 428849856, 429068544, 429287168,
        429505664, 429724064, 429942368, 430160576, 430378656, 430596672, 430814560, 431032352,
        431250048, 431467616, 431685120, 431902496, 432119808, 432336992, 432554080, 432771040,
        432987936, 433204736, 433421408, 433637984, 433854464, 434070848, 434287104, 434503296,
        434719360, 434935360, 435151232, 435367008, 435582656, 435798240, 436013696, 436229088,
        436444352, 436659520, 436874592, 437089568, 437304416, 437519200, 437733856, 437948416,
        438162880, 438377248, 438591520, 438805696, 439019744, 439233728, 439447584, 439661344,
        439875008, 440088576, 440302048, 440515392, 440728672, 440941824, 441154880, 441367872,
        441580736, 441793472, 442006144, 442218720, 442431168, 442643552, 442855808, 443067968,
        443280032, 443492000, 443703872, 443915648, 444127296, 444338880, 444550336, 444761696,
        444972992, 445184160, 445395232, 445606176, 445817056, 446027840, 446238496, 446449088,
        446659552, 446869920, 447080192, 447290400, 447500448, 447710432, 447920320, 448130112,
        448339776, 448549376, 448758848, 448968224, 449177536, 449386720, 449595808, 449804800,
        450013664, 450222464, 450431168, 450639776, 450848256, 451056640, 451264960, 451473152,
        451681248, 451889248, 452097152, 452304960, 452512672, 452720288, 452927808, 453135232,
        453342528, 453549760, 453756864, 453963904, 454170816, 454377632, 454584384, 454791008,
        454997536, 455203968, 455410304, 455616544, 455822688, 456028704, 456234656, 456440512,
        456646240, 456851904, 457057472, 457262912, 457468256, 457673536, 457878688, 458083744,
        458288736, 458493600, 458698368, 458903040, 459107616, 459312096, 459516480, 459720768,
        459924960, 460129056, 460333056, 460536960, 460740736, 460944448, 461148064, 461351584,
        461554976, 461758304, 461961536, 462164640, 462367680, 462570592, 462773440, 462976160,
        463178816, 463381344, 463583776, 463786144, 463988384, 464190560, 464392608, 464594560,
        464796448, 464998208, 465199872, 465401472, 465602944, 465804320, 466005600, 466206816,
        466407904, 466608896, 466809824, 467010624, 467211328, 467411936, 467612480, 467812896,
        468013216, 468213440, 468413600, 468613632, 468813568, 469013440, 469213184, 469412832,
        469612416, 469811872, 470011232, 470210528, 470409696, 470608800, 470807776, 471006688,
        471205472, 471404192, 471602784, 471801312, 471999712, 472198048, 472396288, 472594400,
        472792448, 472990400, 473188256, 473385984, 473583648, 473781216, 473978688, 474176064,
        474373344, 474570528, 474767616, 474964608, 475161504, 475358336, 475555040, 475751648,
        475948192, 476144608, 476340928, 476537184, 476733312, 476929376, 477125344, 477321184,
        477516960, 477712640, 477908224, 478103712, 478299104, 478494400, 478689600, 478884704,
        479079744, 479274656, 479469504, 479664224, 479858880, 480053408, 480247872, 480442240,
        480636512, 480830656, 481024736, 481218752, 481412640, 481606432, 481800128, 481993760,
        482187264, 482380704, 482574016, 482767264, 482960416, 483153472, 483346432, 483539296,
        483732064, 483924768, 484117344, 484309856, 484502240, 484694560, 484886784, 485078912,
        485270944, 485462880, 485654720, 485846464, 486038144, 486229696, 486421184, 486612576,
        486803840, 486995040, 487186176, 487377184, 487568096, 487758912, 487949664, 488140320,
        488330880, 488521312, 488711712, 488901984, 489092160, 489282240, 489472256, 489662176,
        489851968, 490041696, 490231328, 490420896, 490610336, 490799712, 490988960, 491178144,
        491367232, 491556224, 491745120, 491933920, 492122656, 492311264, 492499808, 492688256,
        492876608, 493064864, 493253056, 493441120, 493629120, 493817024, 494004832, 494192544,
        494380160, 494567712, 494755136, 494942496, 495129760, 495316928, 495504000, 495691008,
        495877888, 496064704, 496251424, 496438048, 496624608, 496811040, 496997408, 497183680,
        497369856, 497555936, 497741920, 497927840, 498113632, 498299360, 498484992, 498670560,
        498856000, 499041376, 499226656, 499411840, 499596928, 499781920, 499966848, 500151680,
        500336416, 500521056, 500705600, 500890080, 501074464, 501258752, 501442944, 501627040,
        501811072, 501995008, 502178848, 502362592, 502546240, 502729824, 502913312, 503096704,
        503280000, 503463232, 503646368, 503829408, 504012352, 504195200, 504377984, 504560672,
        504743264, 504925760, 505108192, 505290496, 505472736, 505654912, 505836960, 506018944,
        506200832, 506382624, 506564320, 506745952, 506927488, 507108928, 507290272, 507471552,
        507652736, 507833824, 508014816, 508195744, 508376576, 508557312, 508737952, 508918528,
        509099008, 509279392, 509459680, 509639904, 509820032, 510000064, 510180000, 510359872,
        510539648, 510719328, 510898944, 511078432, 511257856, 511437216, 511616448, 511795616,
        511974688, 512153664, 512332576, 512511392, 512690112, 512868768, 513047296, 513225792,
        513404160, 513582432, 513760640, 513938784, 514116800, 514294752, 514472608, 514650368,
        514828064, 515005664, 515183168, 515360608, 515537952, 515715200, 515892352, 516069440,
        516246432, 516423328, 516600160, 516776896, 516953536, 517130112, 517306592, 517482976,
        517659264, 517835488, 518011616, 518187680, 518363648, 518539520, 518715296, 518891008,
        519066624, 519242144, 519417600, 519592960, 519768256, 519943424, 520118528, 520293568,
        520468480, 520643328, 520818112, 520992800, 521167392, 521341888, 521516320, 521690656,
        521864896, 522039072, 522213152, 522387168, 522561056, 522734912, 522908640, 523082304,
        523255872, 523429376, 523602784, 523776096, 523949312, 524122464, 524295552, 524468512,
        524641440, 524814240, 524986976, 525159616, 525332192, 525504640, 525677056, 525849344,
        526021568, 526193728, 526365792, 526537760, 526709632, 526881440, 527053152, 527224800,
        527396352, 527567840, 527739200, 527910528, 528081728, 528252864, 528423936, 528594880,
        528765760, 528936576, 529107296, 529277920, 529448480, 529618944, 529789344, 529959648,
        530129856, 530300000, 530470048, 530640000, 530809888, 530979712, 531149440, 531319072,
        531488608, 531658080, 531827488, 531996800, 532166016, 532335168, 532504224, 532673184,
        532842080, 533010912, 533179616, 533348288, 533516832, 533685312, 533853728, 534022048,
        534190272, 534358432, 534526496, 534694496, 534862400, 535030240, 535197984, 535365632,
        535533216, 535700704, 535868128, 536035456, 536202720, 536369888, 536536992, 536704000,
        536870912];
    arCheats : ARRAY[0..15] OF STRING(11) := [ // in the order of GVL_DoomC.cht_...
        'idmus', 'iddqd', 'idkfa', 'idfa', 'idspispopd', 'idclip', 'idbeholdv', 'idbeholds', 'idbeholdi', 'idbeholdr', 'idbeholda', 'idbeholdl', 'idbehold', 'idchoppers', 'idclev', 'idmypos'];
    // every sound: how important it is, 1 is the most
    arnSoundPriority : ARRAY[0..108] OF DINT := [
        0, 64, 64, 64, 64, 64, 64, 64, 64, 64, 64, 118, 64, 64, 64, 70, 70, 70, 100, 100,
        100, 100, 119, 78, 78, 96, 96, 96, 96, 96, 96, 78, 78, 78, 96, 32, 98, 98, 98, 98,
        98, 98, 98, 94, 92, 90, 90, 90, 90, 90, 90, 70, 70, 70, 70, 70, 70, 32, 32, 70,
        70, 70, 70, 70, 70, 70, 70, 32, 32, 32, 32, 32, 32, 32, 32, 120, 120, 120, 100, 100,
        100, 78, 60, 64, 70, 70, 64, 60, 100, 100, 100, 32, 32, 60, 70, 70, 70, 70, 70, 70,
        70, 70, 70, 70, 70, 70, 70, 70, 60];
    // every picture of every animation: sprite, frame, steps, action, next, 2 numbers for the action, its own number
    arnStates : ARRAY[0..7735] OF DINT := [
        0, 0, -1, 0, 0, 0, 0, 0, // S_NULL
        1, 4, 0, 1, 0, 0, 0, 1, // S_LIGHTDONE
        2, 0, 1, 2, 2, 0, 0, 2, // S_PUNCH
        2, 0, 1, 3, 3, 0, 0, 3, // S_PUNCHDOWN
        2, 0, 1, 4, 4, 0, 0, 4, // S_PUNCHUP
        2, 1, 4, 0, 6, 0, 0, 5, // S_PUNCH1
        2, 2, 4, 5, 7, 0, 0, 6, // S_PUNCH2
        2, 3, 5, 0, 8, 0, 0, 7, // S_PUNCH3
        2, 2, 4, 0, 9, 0, 0, 8, // S_PUNCH4
        2, 1, 5, 6, 2, 0, 0, 9, // S_PUNCH5
        3, 0, 1, 2, 10, 0, 0, 10, // S_PISTOL
        3, 0, 1, 3, 11, 0, 0, 11, // S_PISTOLDOWN
        3, 0, 1, 4, 12, 0, 0, 12, // S_PISTOLUP
        3, 0, 4, 0, 14, 0, 0, 13, // S_PISTOL1
        3, 1, 6, 7, 15, 0, 0, 14, // S_PISTOL2
        3, 2, 4, 0, 16, 0, 0, 15, // S_PISTOL3
        3, 1, 5, 6, 10, 0, 0, 16, // S_PISTOL4
        4, 32768, 7, 8, 1, 0, 0, 17, // S_PISTOLFLASH
        1, 0, 1, 2, 18, 0, 0, 18, // S_SGUN
        1, 0, 1, 3, 19, 0, 0, 19, // S_SGUNDOWN
        1, 0, 1, 4, 20, 0, 0, 20, // S_SGUNUP
        1, 0, 3, 0, 22, 0, 0, 21, // S_SGUN1
        1, 0, 7, 9, 23, 0, 0, 22, // S_SGUN2
        1, 1, 5, 0, 24, 0, 0, 23, // S_SGUN3
        1, 2, 5, 0, 25, 0, 0, 24, // S_SGUN4
        1, 3, 4, 0, 26, 0, 0, 25, // S_SGUN5
        1, 2, 5, 0, 27, 0, 0, 26, // S_SGUN6
        1, 1, 5, 0, 28, 0, 0, 27, // S_SGUN7
        1, 0, 3, 0, 29, 0, 0, 28, // S_SGUN8
        1, 0, 7, 6, 18, 0, 0, 29, // S_SGUN9
        5, 32768, 4, 8, 31, 0, 0, 30, // S_SGUNFLASH1
        5, 32769, 3, 10, 1, 0, 0, 31, // S_SGUNFLASH2
        6, 0, 1, 2, 32, 0, 0, 32, // S_DSGUN
        6, 0, 1, 3, 33, 0, 0, 33, // S_DSGUNDOWN
        6, 0, 1, 4, 34, 0, 0, 34, // S_DSGUNUP
        6, 0, 3, 0, 36, 0, 0, 35, // S_DSGUN1
        6, 0, 7, 11, 37, 0, 0, 36, // S_DSGUN2
        6, 1, 7, 0, 38, 0, 0, 37, // S_DSGUN3
        6, 2, 7, 12, 39, 0, 0, 38, // S_DSGUN4
        6, 3, 7, 13, 40, 0, 0, 39, // S_DSGUN5
        6, 4, 7, 0, 41, 0, 0, 40, // S_DSGUN6
        6, 5, 7, 14, 42, 0, 0, 41, // S_DSGUN7
        6, 6, 6, 0, 43, 0, 0, 42, // S_DSGUN8
        6, 7, 6, 15, 44, 0, 0, 43, // S_DSGUN9
        6, 0, 5, 6, 32, 0, 0, 44, // S_DSGUN10
        6, 1, 7, 0, 46, 0, 0, 45, // S_DSNR1
        6, 0, 3, 0, 33, 0, 0, 46, // S_DSNR2
        6, 32776, 5, 8, 48, 0, 0, 47, // S_DSGUNFLASH1
        6, 32777, 4, 10, 1, 0, 0, 48, // S_DSGUNFLASH2
        7, 0, 1, 2, 49, 0, 0, 49, // S_CHAIN
        7, 0, 1, 3, 50, 0, 0, 50, // S_CHAINDOWN
        7, 0, 1, 4, 51, 0, 0, 51, // S_CHAINUP
        7, 0, 4, 16, 53, 0, 0, 52, // S_CHAIN1
        7, 1, 4, 16, 54, 0, 0, 53, // S_CHAIN2
        7, 1, 0, 6, 49, 0, 0, 54, // S_CHAIN3
        8, 32768, 5, 8, 1, 0, 0, 55, // S_CHAINFLASH1
        8, 32769, 5, 10, 1, 0, 0, 56, // S_CHAINFLASH2
        9, 0, 1, 2, 57, 0, 0, 57, // S_MISSILE
        9, 0, 1, 3, 58, 0, 0, 58, // S_MISSILEDOWN
        9, 0, 1, 4, 59, 0, 0, 59, // S_MISSILEUP
        9, 1, 8, 17, 61, 0, 0, 60, // S_MISSILE1
        9, 1, 12, 18, 62, 0, 0, 61, // S_MISSILE2
        9, 1, 0, 6, 57, 0, 0, 62, // S_MISSILE3
        10, 32768, 3, 8, 64, 0, 0, 63, // S_MISSILEFLASH1
        10, 32769, 4, 0, 65, 0, 0, 64, // S_MISSILEFLASH2
        10, 32770, 4, 10, 66, 0, 0, 65, // S_MISSILEFLASH3
        10, 32771, 4, 10, 1, 0, 0, 66, // S_MISSILEFLASH4
        11, 2, 4, 2, 68, 0, 0, 67, // S_SAW
        11, 3, 4, 2, 67, 0, 0, 68, // S_SAWB
        11, 2, 1, 3, 69, 0, 0, 69, // S_SAWDOWN
        11, 2, 1, 4, 70, 0, 0, 70, // S_SAWUP
        11, 0, 4, 19, 72, 0, 0, 71, // S_SAW1
        11, 1, 4, 19, 73, 0, 0, 72, // S_SAW2
        11, 1, 0, 6, 67, 0, 0, 73, // S_SAW3
        12, 0, 1, 2, 74, 0, 0, 74, // S_PLASMA
        12, 0, 1, 3, 75, 0, 0, 75, // S_PLASMADOWN
        12, 0, 1, 4, 76, 0, 0, 76, // S_PLASMAUP
        12, 0, 3, 20, 78, 0, 0, 77, // S_PLASMA1
        12, 1, 20, 6, 74, 0, 0, 78, // S_PLASMA2
        13, 32768, 4, 8, 1, 0, 0, 79, // S_PLASMAFLASH1
        13, 32769, 4, 8, 1, 0, 0, 80, // S_PLASMAFLASH2
        14, 0, 1, 2, 81, 0, 0, 81, // S_BFG
        14, 0, 1, 3, 82, 0, 0, 82, // S_BFGDOWN
        14, 0, 1, 4, 83, 0, 0, 83, // S_BFGUP
        14, 0, 20, 21, 85, 0, 0, 84, // S_BFG1
        14, 1, 10, 17, 86, 0, 0, 85, // S_BFG2
        14, 1, 10, 22, 87, 0, 0, 86, // S_BFG3
        14, 1, 20, 6, 81, 0, 0, 87, // S_BFG4
        15, 32768, 11, 8, 89, 0, 0, 88, // S_BFGFLASH1
        15, 32769, 6, 10, 1, 0, 0, 89, // S_BFGFLASH2
        16, 2, 8, 0, 91, 0, 0, 90, // S_BLOOD1
        16, 1, 8, 0, 92, 0, 0, 91, // S_BLOOD2
        16, 0, 8, 0, 0, 0, 0, 92, // S_BLOOD3
        17, 32768, 4, 0, 94, 0, 0, 93, // S_PUFF1
        17, 1, 4, 0, 95, 0, 0, 94, // S_PUFF2
        17, 2, 4, 0, 96, 0, 0, 95, // S_PUFF3
        17, 3, 4, 0, 0, 0, 0, 96, // S_PUFF4
        18, 32768, 4, 0, 98, 0, 0, 97, // S_TBALL1
        18, 32769, 4, 0, 97, 0, 0, 98, // S_TBALL2
        18, 32770, 6, 0, 100, 0, 0, 99, // S_TBALLX1
        18, 32771, 6, 0, 101, 0, 0, 100, // S_TBALLX2
        18, 32772, 6, 0, 0, 0, 0, 101, // S_TBALLX3
        19, 32768, 4, 0, 103, 0, 0, 102, // S_RBALL1
        19, 32769, 4, 0, 102, 0, 0, 103, // S_RBALL2
        19, 32770, 6, 0, 105, 0, 0, 104, // S_RBALLX1
        19, 32771, 6, 0, 106, 0, 0, 105, // S_RBALLX2
        19, 32772, 6, 0, 0, 0, 0, 106, // S_RBALLX3
        20, 32768, 6, 0, 108, 0, 0, 107, // S_PLASBALL
        20, 32769, 6, 0, 107, 0, 0, 108, // S_PLASBALL2
        21, 32768, 4, 0, 110, 0, 0, 109, // S_PLASEXP
        21, 32769, 4, 0, 111, 0, 0, 110, // S_PLASEXP2
        21, 32770, 4, 0, 112, 0, 0, 111, // S_PLASEXP3
        21, 32771, 4, 0, 113, 0, 0, 112, // S_PLASEXP4
        21, 32772, 4, 0, 0, 0, 0, 113, // S_PLASEXP5
        22, 32768, 1, 0, 114, 0, 0, 114, // S_ROCKET
        23, 32768, 4, 0, 116, 0, 0, 115, // S_BFGSHOT
        23, 32769, 4, 0, 115, 0, 0, 116, // S_BFGSHOT2
        24, 32768, 8, 0, 118, 0, 0, 117, // S_BFGLAND
        24, 32769, 8, 0, 119, 0, 0, 118, // S_BFGLAND2
        24, 32770, 8, 23, 120, 0, 0, 119, // S_BFGLAND3
        24, 32771, 8, 0, 121, 0, 0, 120, // S_BFGLAND4
        24, 32772, 8, 0, 122, 0, 0, 121, // S_BFGLAND5
        24, 32773, 8, 0, 0, 0, 0, 122, // S_BFGLAND6
        25, 32768, 8, 0, 124, 0, 0, 123, // S_BFGEXP
        25, 32769, 8, 0, 125, 0, 0, 124, // S_BFGEXP2
        25, 32770, 8, 0, 126, 0, 0, 125, // S_BFGEXP3
        25, 32771, 8, 0, 0, 0, 0, 126, // S_BFGEXP4
        22, 32769, 8, 24, 128, 0, 0, 127, // S_EXPLODE1
        22, 32770, 6, 0, 129, 0, 0, 128, // S_EXPLODE2
        22, 32771, 4, 0, 0, 0, 0, 129, // S_EXPLODE3
        26, 32768, 6, 0, 131, 0, 0, 130, // S_TFOG
        26, 32769, 6, 0, 132, 0, 0, 131, // S_TFOG01
        26, 32768, 6, 0, 133, 0, 0, 132, // S_TFOG02
        26, 32769, 6, 0, 134, 0, 0, 133, // S_TFOG2
        26, 32770, 6, 0, 135, 0, 0, 134, // S_TFOG3
        26, 32771, 6, 0, 136, 0, 0, 135, // S_TFOG4
        26, 32772, 6, 0, 137, 0, 0, 136, // S_TFOG5
        26, 32773, 6, 0, 138, 0, 0, 137, // S_TFOG6
        26, 32774, 6, 0, 139, 0, 0, 138, // S_TFOG7
        26, 32775, 6, 0, 140, 0, 0, 139, // S_TFOG8
        26, 32776, 6, 0, 141, 0, 0, 140, // S_TFOG9
        26, 32777, 6, 0, 0, 0, 0, 141, // S_TFOG10
        27, 32768, 6, 0, 143, 0, 0, 142, // S_IFOG
        27, 32769, 6, 0, 144, 0, 0, 143, // S_IFOG01
        27, 32768, 6, 0, 145, 0, 0, 144, // S_IFOG02
        27, 32769, 6, 0, 146, 0, 0, 145, // S_IFOG2
        27, 32770, 6, 0, 147, 0, 0, 146, // S_IFOG3
        27, 32771, 6, 0, 148, 0, 0, 147, // S_IFOG4
        27, 32772, 6, 0, 0, 0, 0, 148, // S_IFOG5
        28, 0, -1, 0, 0, 0, 0, 149, // S_PLAY
        28, 0, 4, 0, 151, 0, 0, 150, // S_PLAY_RUN1
        28, 1, 4, 0, 152, 0, 0, 151, // S_PLAY_RUN2
        28, 2, 4, 0, 153, 0, 0, 152, // S_PLAY_RUN3
        28, 3, 4, 0, 150, 0, 0, 153, // S_PLAY_RUN4
        28, 4, 12, 0, 149, 0, 0, 154, // S_PLAY_ATK1
        28, 32773, 6, 0, 154, 0, 0, 155, // S_PLAY_ATK2
        28, 6, 4, 0, 157, 0, 0, 156, // S_PLAY_PAIN
        28, 6, 4, 25, 149, 0, 0, 157, // S_PLAY_PAIN2
        28, 7, 10, 0, 159, 0, 0, 158, // S_PLAY_DIE1
        28, 8, 10, 26, 160, 0, 0, 159, // S_PLAY_DIE2
        28, 9, 10, 27, 161, 0, 0, 160, // S_PLAY_DIE3
        28, 10, 10, 0, 162, 0, 0, 161, // S_PLAY_DIE4
        28, 11, 10, 0, 163, 0, 0, 162, // S_PLAY_DIE5
        28, 12, 10, 0, 164, 0, 0, 163, // S_PLAY_DIE6
        28, 13, -1, 0, 0, 0, 0, 164, // S_PLAY_DIE7
        28, 14, 5, 0, 166, 0, 0, 165, // S_PLAY_XDIE1
        28, 15, 5, 28, 167, 0, 0, 166, // S_PLAY_XDIE2
        28, 16, 5, 27, 168, 0, 0, 167, // S_PLAY_XDIE3
        28, 17, 5, 0, 169, 0, 0, 168, // S_PLAY_XDIE4
        28, 18, 5, 0, 170, 0, 0, 169, // S_PLAY_XDIE5
        28, 19, 5, 0, 171, 0, 0, 170, // S_PLAY_XDIE6
        28, 20, 5, 0, 172, 0, 0, 171, // S_PLAY_XDIE7
        28, 21, 5, 0, 173, 0, 0, 172, // S_PLAY_XDIE8
        28, 22, -1, 0, 0, 0, 0, 173, // S_PLAY_XDIE9
        29, 0, 10, 29, 175, 0, 0, 174, // S_POSS_STND
        29, 1, 10, 29, 174, 0, 0, 175, // S_POSS_STND2
        29, 0, 4, 30, 177, 0, 0, 176, // S_POSS_RUN1
        29, 0, 4, 30, 178, 0, 0, 177, // S_POSS_RUN2
        29, 1, 4, 30, 179, 0, 0, 178, // S_POSS_RUN3
        29, 1, 4, 30, 180, 0, 0, 179, // S_POSS_RUN4
        29, 2, 4, 30, 181, 0, 0, 180, // S_POSS_RUN5
        29, 2, 4, 30, 182, 0, 0, 181, // S_POSS_RUN6
        29, 3, 4, 30, 183, 0, 0, 182, // S_POSS_RUN7
        29, 3, 4, 30, 176, 0, 0, 183, // S_POSS_RUN8
        29, 4, 10, 31, 185, 0, 0, 184, // S_POSS_ATK1
        29, 5, 8, 32, 186, 0, 0, 185, // S_POSS_ATK2
        29, 4, 8, 0, 176, 0, 0, 186, // S_POSS_ATK3
        29, 6, 3, 0, 188, 0, 0, 187, // S_POSS_PAIN
        29, 6, 3, 25, 176, 0, 0, 188, // S_POSS_PAIN2
        29, 7, 5, 0, 190, 0, 0, 189, // S_POSS_DIE1
        29, 8, 5, 33, 191, 0, 0, 190, // S_POSS_DIE2
        29, 9, 5, 27, 192, 0, 0, 191, // S_POSS_DIE3
        29, 10, 5, 0, 193, 0, 0, 192, // S_POSS_DIE4
        29, 11, -1, 0, 0, 0, 0, 193, // S_POSS_DIE5
        29, 12, 5, 0, 195, 0, 0, 194, // S_POSS_XDIE1
        29, 13, 5, 28, 196, 0, 0, 195, // S_POSS_XDIE2
        29, 14, 5, 27, 197, 0, 0, 196, // S_POSS_XDIE3
        29, 15, 5, 0, 198, 0, 0, 197, // S_POSS_XDIE4
        29, 16, 5, 0, 199, 0, 0, 198, // S_POSS_XDIE5
        29, 17, 5, 0, 200, 0, 0, 199, // S_POSS_XDIE6
        29, 18, 5, 0, 201, 0, 0, 200, // S_POSS_XDIE7
        29, 19, 5, 0, 202, 0, 0, 201, // S_POSS_XDIE8
        29, 20, -1, 0, 0, 0, 0, 202, // S_POSS_XDIE9
        29, 10, 5, 0, 204, 0, 0, 203, // S_POSS_RAISE1
        29, 9, 5, 0, 205, 0, 0, 204, // S_POSS_RAISE2
        29, 8, 5, 0, 206, 0, 0, 205, // S_POSS_RAISE3
        29, 7, 5, 0, 176, 0, 0, 206, // S_POSS_RAISE4
        30, 0, 10, 29, 208, 0, 0, 207, // S_SPOS_STND
        30, 1, 10, 29, 207, 0, 0, 208, // S_SPOS_STND2
        30, 0, 3, 30, 210, 0, 0, 209, // S_SPOS_RUN1
        30, 0, 3, 30, 211, 0, 0, 210, // S_SPOS_RUN2
        30, 1, 3, 30, 212, 0, 0, 211, // S_SPOS_RUN3
        30, 1, 3, 30, 213, 0, 0, 212, // S_SPOS_RUN4
        30, 2, 3, 30, 214, 0, 0, 213, // S_SPOS_RUN5
        30, 2, 3, 30, 215, 0, 0, 214, // S_SPOS_RUN6
        30, 3, 3, 30, 216, 0, 0, 215, // S_SPOS_RUN7
        30, 3, 3, 30, 209, 0, 0, 216, // S_SPOS_RUN8
        30, 4, 10, 31, 218, 0, 0, 217, // S_SPOS_ATK1
        30, 32773, 10, 34, 219, 0, 0, 218, // S_SPOS_ATK2
        30, 4, 10, 0, 209, 0, 0, 219, // S_SPOS_ATK3
        30, 6, 3, 0, 221, 0, 0, 220, // S_SPOS_PAIN
        30, 6, 3, 25, 209, 0, 0, 221, // S_SPOS_PAIN2
        30, 7, 5, 0, 223, 0, 0, 222, // S_SPOS_DIE1
        30, 8, 5, 33, 224, 0, 0, 223, // S_SPOS_DIE2
        30, 9, 5, 27, 225, 0, 0, 224, // S_SPOS_DIE3
        30, 10, 5, 0, 226, 0, 0, 225, // S_SPOS_DIE4
        30, 11, -1, 0, 0, 0, 0, 226, // S_SPOS_DIE5
        30, 12, 5, 0, 228, 0, 0, 227, // S_SPOS_XDIE1
        30, 13, 5, 28, 229, 0, 0, 228, // S_SPOS_XDIE2
        30, 14, 5, 27, 230, 0, 0, 229, // S_SPOS_XDIE3
        30, 15, 5, 0, 231, 0, 0, 230, // S_SPOS_XDIE4
        30, 16, 5, 0, 232, 0, 0, 231, // S_SPOS_XDIE5
        30, 17, 5, 0, 233, 0, 0, 232, // S_SPOS_XDIE6
        30, 18, 5, 0, 234, 0, 0, 233, // S_SPOS_XDIE7
        30, 19, 5, 0, 235, 0, 0, 234, // S_SPOS_XDIE8
        30, 20, -1, 0, 0, 0, 0, 235, // S_SPOS_XDIE9
        30, 11, 5, 0, 237, 0, 0, 236, // S_SPOS_RAISE1
        30, 10, 5, 0, 238, 0, 0, 237, // S_SPOS_RAISE2
        30, 9, 5, 0, 239, 0, 0, 238, // S_SPOS_RAISE3
        30, 8, 5, 0, 240, 0, 0, 239, // S_SPOS_RAISE4
        30, 7, 5, 0, 209, 0, 0, 240, // S_SPOS_RAISE5
        31, 0, 10, 29, 242, 0, 0, 241, // S_VILE_STND
        31, 1, 10, 29, 241, 0, 0, 242, // S_VILE_STND2
        31, 0, 2, 35, 244, 0, 0, 243, // S_VILE_RUN1
        31, 0, 2, 35, 245, 0, 0, 244, // S_VILE_RUN2
        31, 1, 2, 35, 246, 0, 0, 245, // S_VILE_RUN3
        31, 1, 2, 35, 247, 0, 0, 246, // S_VILE_RUN4
        31, 2, 2, 35, 248, 0, 0, 247, // S_VILE_RUN5
        31, 2, 2, 35, 249, 0, 0, 248, // S_VILE_RUN6
        31, 3, 2, 35, 250, 0, 0, 249, // S_VILE_RUN7
        31, 3, 2, 35, 251, 0, 0, 250, // S_VILE_RUN8
        31, 4, 2, 35, 252, 0, 0, 251, // S_VILE_RUN9
        31, 4, 2, 35, 253, 0, 0, 252, // S_VILE_RUN10
        31, 5, 2, 35, 254, 0, 0, 253, // S_VILE_RUN11
        31, 5, 2, 35, 243, 0, 0, 254, // S_VILE_RUN12
        31, 32774, 0, 36, 256, 0, 0, 255, // S_VILE_ATK1
        31, 32774, 10, 31, 257, 0, 0, 256, // S_VILE_ATK2
        31, 32775, 8, 37, 258, 0, 0, 257, // S_VILE_ATK3
        31, 32776, 8, 31, 259, 0, 0, 258, // S_VILE_ATK4
        31, 32777, 8, 31, 260, 0, 0, 259, // S_VILE_ATK5
        31, 32778, 8, 31, 261, 0, 0, 260, // S_VILE_ATK6
        31, 32779, 8, 31, 262, 0, 0, 261, // S_VILE_ATK7
        31, 32780, 8, 31, 263, 0, 0, 262, // S_VILE_ATK8
        31, 32781, 8, 31, 264, 0, 0, 263, // S_VILE_ATK9
        31, 32782, 8, 38, 265, 0, 0, 264, // S_VILE_ATK10
        31, 32783, 20, 0, 243, 0, 0, 265, // S_VILE_ATK11
        31, 32794, 10, 0, 267, 0, 0, 266, // S_VILE_HEAL1
        31, 32795, 10, 0, 268, 0, 0, 267, // S_VILE_HEAL2
        31, 32796, 10, 0, 243, 0, 0, 268, // S_VILE_HEAL3
        31, 16, 5, 0, 270, 0, 0, 269, // S_VILE_PAIN
        31, 16, 5, 25, 243, 0, 0, 270, // S_VILE_PAIN2
        31, 16, 7, 0, 272, 0, 0, 271, // S_VILE_DIE1
        31, 17, 7, 33, 273, 0, 0, 272, // S_VILE_DIE2
        31, 18, 7, 27, 274, 0, 0, 273, // S_VILE_DIE3
        31, 19, 7, 0, 275, 0, 0, 274, // S_VILE_DIE4
        31, 20, 7, 0, 276, 0, 0, 275, // S_VILE_DIE5
        31, 21, 7, 0, 277, 0, 0, 276, // S_VILE_DIE6
        31, 22, 7, 0, 278, 0, 0, 277, // S_VILE_DIE7
        31, 23, 5, 0, 279, 0, 0, 278, // S_VILE_DIE8
        31, 24, 5, 0, 280, 0, 0, 279, // S_VILE_DIE9
        31, 25, -1, 0, 0, 0, 0, 280, // S_VILE_DIE10
        32, 32768, 2, 39, 282, 0, 0, 281, // S_FIRE1
        32, 32769, 2, 40, 283, 0, 0, 282, // S_FIRE2
        32, 32768, 2, 40, 284, 0, 0, 283, // S_FIRE3
        32, 32769, 2, 40, 285, 0, 0, 284, // S_FIRE4
        32, 32770, 2, 41, 286, 0, 0, 285, // S_FIRE5
        32, 32769, 2, 40, 287, 0, 0, 286, // S_FIRE6
        32, 32770, 2, 40, 288, 0, 0, 287, // S_FIRE7
        32, 32769, 2, 40, 289, 0, 0, 288, // S_FIRE8
        32, 32770, 2, 40, 290, 0, 0, 289, // S_FIRE9
        32, 32771, 2, 40, 291, 0, 0, 290, // S_FIRE10
        32, 32770, 2, 40, 292, 0, 0, 291, // S_FIRE11
        32, 32771, 2, 40, 293, 0, 0, 292, // S_FIRE12
        32, 32770, 2, 40, 294, 0, 0, 293, // S_FIRE13
        32, 32771, 2, 40, 295, 0, 0, 294, // S_FIRE14
        32, 32772, 2, 40, 296, 0, 0, 295, // S_FIRE15
        32, 32771, 2, 40, 297, 0, 0, 296, // S_FIRE16
        32, 32772, 2, 40, 298, 0, 0, 297, // S_FIRE17
        32, 32771, 2, 40, 299, 0, 0, 298, // S_FIRE18
        32, 32772, 2, 41, 300, 0, 0, 299, // S_FIRE19
        32, 32773, 2, 40, 301, 0, 0, 300, // S_FIRE20
        32, 32772, 2, 40, 302, 0, 0, 301, // S_FIRE21
        32, 32773, 2, 40, 303, 0, 0, 302, // S_FIRE22
        32, 32772, 2, 40, 304, 0, 0, 303, // S_FIRE23
        32, 32773, 2, 40, 305, 0, 0, 304, // S_FIRE24
        32, 32774, 2, 40, 306, 0, 0, 305, // S_FIRE25
        32, 32775, 2, 40, 307, 0, 0, 306, // S_FIRE26
        32, 32774, 2, 40, 308, 0, 0, 307, // S_FIRE27
        32, 32775, 2, 40, 309, 0, 0, 308, // S_FIRE28
        32, 32774, 2, 40, 310, 0, 0, 309, // S_FIRE29
        32, 32775, 2, 40, 0, 0, 0, 310, // S_FIRE30
        17, 1, 4, 0, 312, 0, 0, 311, // S_SMOKE1
        17, 2, 4, 0, 313, 0, 0, 312, // S_SMOKE2
        17, 1, 4, 0, 314, 0, 0, 313, // S_SMOKE3
        17, 2, 4, 0, 315, 0, 0, 314, // S_SMOKE4
        17, 3, 4, 0, 0, 0, 0, 315, // S_SMOKE5
        33, 32768, 2, 42, 317, 0, 0, 316, // S_TRACER
        33, 32769, 2, 42, 316, 0, 0, 317, // S_TRACER2
        34, 32768, 8, 0, 319, 0, 0, 318, // S_TRACEEXP1
        34, 32769, 6, 0, 320, 0, 0, 319, // S_TRACEEXP2
        34, 32770, 4, 0, 0, 0, 0, 320, // S_TRACEEXP3
        35, 0, 10, 29, 322, 0, 0, 321, // S_SKEL_STND
        35, 1, 10, 29, 321, 0, 0, 322, // S_SKEL_STND2
        35, 0, 2, 30, 324, 0, 0, 323, // S_SKEL_RUN1
        35, 0, 2, 30, 325, 0, 0, 324, // S_SKEL_RUN2
        35, 1, 2, 30, 326, 0, 0, 325, // S_SKEL_RUN3
        35, 1, 2, 30, 327, 0, 0, 326, // S_SKEL_RUN4
        35, 2, 2, 30, 328, 0, 0, 327, // S_SKEL_RUN5
        35, 2, 2, 30, 329, 0, 0, 328, // S_SKEL_RUN6
        35, 3, 2, 30, 330, 0, 0, 329, // S_SKEL_RUN7
        35, 3, 2, 30, 331, 0, 0, 330, // S_SKEL_RUN8
        35, 4, 2, 30, 332, 0, 0, 331, // S_SKEL_RUN9
        35, 4, 2, 30, 333, 0, 0, 332, // S_SKEL_RUN10
        35, 5, 2, 30, 334, 0, 0, 333, // S_SKEL_RUN11
        35, 5, 2, 30, 323, 0, 0, 334, // S_SKEL_RUN12
        35, 6, 0, 31, 336, 0, 0, 335, // S_SKEL_FIST1
        35, 6, 6, 43, 337, 0, 0, 336, // S_SKEL_FIST2
        35, 7, 6, 31, 338, 0, 0, 337, // S_SKEL_FIST3
        35, 8, 6, 44, 323, 0, 0, 338, // S_SKEL_FIST4
        35, 32777, 0, 31, 340, 0, 0, 339, // S_SKEL_MISS1
        35, 32777, 10, 31, 341, 0, 0, 340, // S_SKEL_MISS2
        35, 10, 10, 45, 342, 0, 0, 341, // S_SKEL_MISS3
        35, 10, 10, 31, 323, 0, 0, 342, // S_SKEL_MISS4
        35, 11, 5, 0, 344, 0, 0, 343, // S_SKEL_PAIN
        35, 11, 5, 25, 323, 0, 0, 344, // S_SKEL_PAIN2
        35, 11, 7, 0, 346, 0, 0, 345, // S_SKEL_DIE1
        35, 12, 7, 0, 347, 0, 0, 346, // S_SKEL_DIE2
        35, 13, 7, 33, 348, 0, 0, 347, // S_SKEL_DIE3
        35, 14, 7, 27, 349, 0, 0, 348, // S_SKEL_DIE4
        35, 15, 7, 0, 350, 0, 0, 349, // S_SKEL_DIE5
        35, 16, -1, 0, 0, 0, 0, 350, // S_SKEL_DIE6
        35, 16, 5, 0, 352, 0, 0, 351, // S_SKEL_RAISE1
        35, 15, 5, 0, 353, 0, 0, 352, // S_SKEL_RAISE2
        35, 14, 5, 0, 354, 0, 0, 353, // S_SKEL_RAISE3
        35, 13, 5, 0, 355, 0, 0, 354, // S_SKEL_RAISE4
        35, 12, 5, 0, 356, 0, 0, 355, // S_SKEL_RAISE5
        35, 11, 5, 0, 323, 0, 0, 356, // S_SKEL_RAISE6
        36, 32768, 4, 0, 358, 0, 0, 357, // S_FATSHOT1
        36, 32769, 4, 0, 357, 0, 0, 358, // S_FATSHOT2
        22, 32769, 8, 0, 360, 0, 0, 359, // S_FATSHOTX1
        22, 32770, 6, 0, 361, 0, 0, 360, // S_FATSHOTX2
        22, 32771, 4, 0, 0, 0, 0, 361, // S_FATSHOTX3
        37, 0, 15, 29, 363, 0, 0, 362, // S_FATT_STND
        37, 1, 15, 29, 362, 0, 0, 363, // S_FATT_STND2
        37, 0, 4, 30, 365, 0, 0, 364, // S_FATT_RUN1
        37, 0, 4, 30, 366, 0, 0, 365, // S_FATT_RUN2
        37, 1, 4, 30, 367, 0, 0, 366, // S_FATT_RUN3
        37, 1, 4, 30, 368, 0, 0, 367, // S_FATT_RUN4
        37, 2, 4, 30, 369, 0, 0, 368, // S_FATT_RUN5
        37, 2, 4, 30, 370, 0, 0, 369, // S_FATT_RUN6
        37, 3, 4, 30, 371, 0, 0, 370, // S_FATT_RUN7
        37, 3, 4, 30, 372, 0, 0, 371, // S_FATT_RUN8
        37, 4, 4, 30, 373, 0, 0, 372, // S_FATT_RUN9
        37, 4, 4, 30, 374, 0, 0, 373, // S_FATT_RUN10
        37, 5, 4, 30, 375, 0, 0, 374, // S_FATT_RUN11
        37, 5, 4, 30, 364, 0, 0, 375, // S_FATT_RUN12
        37, 6, 20, 46, 377, 0, 0, 376, // S_FATT_ATK1
        37, 32775, 10, 47, 378, 0, 0, 377, // S_FATT_ATK2
        37, 8, 5, 31, 379, 0, 0, 378, // S_FATT_ATK3
        37, 6, 5, 31, 380, 0, 0, 379, // S_FATT_ATK4
        37, 32775, 10, 48, 381, 0, 0, 380, // S_FATT_ATK5
        37, 8, 5, 31, 382, 0, 0, 381, // S_FATT_ATK6
        37, 6, 5, 31, 383, 0, 0, 382, // S_FATT_ATK7
        37, 32775, 10, 49, 384, 0, 0, 383, // S_FATT_ATK8
        37, 8, 5, 31, 385, 0, 0, 384, // S_FATT_ATK9
        37, 6, 5, 31, 364, 0, 0, 385, // S_FATT_ATK10
        37, 9, 3, 0, 387, 0, 0, 386, // S_FATT_PAIN
        37, 9, 3, 25, 364, 0, 0, 387, // S_FATT_PAIN2
        37, 10, 6, 0, 389, 0, 0, 388, // S_FATT_DIE1
        37, 11, 6, 33, 390, 0, 0, 389, // S_FATT_DIE2
        37, 12, 6, 27, 391, 0, 0, 390, // S_FATT_DIE3
        37, 13, 6, 0, 392, 0, 0, 391, // S_FATT_DIE4
        37, 14, 6, 0, 393, 0, 0, 392, // S_FATT_DIE5
        37, 15, 6, 0, 394, 0, 0, 393, // S_FATT_DIE6
        37, 16, 6, 0, 395, 0, 0, 394, // S_FATT_DIE7
        37, 17, 6, 0, 396, 0, 0, 395, // S_FATT_DIE8
        37, 18, 6, 0, 397, 0, 0, 396, // S_FATT_DIE9
        37, 19, -1, 50, 0, 0, 0, 397, // S_FATT_DIE10
        37, 17, 5, 0, 399, 0, 0, 398, // S_FATT_RAISE1
        37, 16, 5, 0, 400, 0, 0, 399, // S_FATT_RAISE2
        37, 15, 5, 0, 401, 0, 0, 400, // S_FATT_RAISE3
        37, 14, 5, 0, 402, 0, 0, 401, // S_FATT_RAISE4
        37, 13, 5, 0, 403, 0, 0, 402, // S_FATT_RAISE5
        37, 12, 5, 0, 404, 0, 0, 403, // S_FATT_RAISE6
        37, 11, 5, 0, 405, 0, 0, 404, // S_FATT_RAISE7
        37, 10, 5, 0, 364, 0, 0, 405, // S_FATT_RAISE8
        38, 0, 10, 29, 407, 0, 0, 406, // S_CPOS_STND
        38, 1, 10, 29, 406, 0, 0, 407, // S_CPOS_STND2
        38, 0, 3, 30, 409, 0, 0, 408, // S_CPOS_RUN1
        38, 0, 3, 30, 410, 0, 0, 409, // S_CPOS_RUN2
        38, 1, 3, 30, 411, 0, 0, 410, // S_CPOS_RUN3
        38, 1, 3, 30, 412, 0, 0, 411, // S_CPOS_RUN4
        38, 2, 3, 30, 413, 0, 0, 412, // S_CPOS_RUN5
        38, 2, 3, 30, 414, 0, 0, 413, // S_CPOS_RUN6
        38, 3, 3, 30, 415, 0, 0, 414, // S_CPOS_RUN7
        38, 3, 3, 30, 408, 0, 0, 415, // S_CPOS_RUN8
        38, 4, 10, 31, 417, 0, 0, 416, // S_CPOS_ATK1
        38, 32773, 4, 51, 418, 0, 0, 417, // S_CPOS_ATK2
        38, 32772, 4, 51, 419, 0, 0, 418, // S_CPOS_ATK3
        38, 5, 1, 52, 417, 0, 0, 419, // S_CPOS_ATK4
        38, 6, 3, 0, 421, 0, 0, 420, // S_CPOS_PAIN
        38, 6, 3, 25, 408, 0, 0, 421, // S_CPOS_PAIN2
        38, 7, 5, 0, 423, 0, 0, 422, // S_CPOS_DIE1
        38, 8, 5, 33, 424, 0, 0, 423, // S_CPOS_DIE2
        38, 9, 5, 27, 425, 0, 0, 424, // S_CPOS_DIE3
        38, 10, 5, 0, 426, 0, 0, 425, // S_CPOS_DIE4
        38, 11, 5, 0, 427, 0, 0, 426, // S_CPOS_DIE5
        38, 12, 5, 0, 428, 0, 0, 427, // S_CPOS_DIE6
        38, 13, -1, 0, 0, 0, 0, 428, // S_CPOS_DIE7
        38, 14, 5, 0, 430, 0, 0, 429, // S_CPOS_XDIE1
        38, 15, 5, 28, 431, 0, 0, 430, // S_CPOS_XDIE2
        38, 16, 5, 27, 432, 0, 0, 431, // S_CPOS_XDIE3
        38, 17, 5, 0, 433, 0, 0, 432, // S_CPOS_XDIE4
        38, 18, 5, 0, 434, 0, 0, 433, // S_CPOS_XDIE5
        38, 19, -1, 0, 0, 0, 0, 434, // S_CPOS_XDIE6
        38, 13, 5, 0, 436, 0, 0, 435, // S_CPOS_RAISE1
        38, 12, 5, 0, 437, 0, 0, 436, // S_CPOS_RAISE2
        38, 11, 5, 0, 438, 0, 0, 437, // S_CPOS_RAISE3
        38, 10, 5, 0, 439, 0, 0, 438, // S_CPOS_RAISE4
        38, 9, 5, 0, 440, 0, 0, 439, // S_CPOS_RAISE5
        38, 8, 5, 0, 441, 0, 0, 440, // S_CPOS_RAISE6
        38, 7, 5, 0, 408, 0, 0, 441, // S_CPOS_RAISE7
        0, 0, 10, 29, 443, 0, 0, 442, // S_TROO_STND
        0, 1, 10, 29, 442, 0, 0, 443, // S_TROO_STND2
        0, 0, 3, 30, 445, 0, 0, 444, // S_TROO_RUN1
        0, 0, 3, 30, 446, 0, 0, 445, // S_TROO_RUN2
        0, 1, 3, 30, 447, 0, 0, 446, // S_TROO_RUN3
        0, 1, 3, 30, 448, 0, 0, 447, // S_TROO_RUN4
        0, 2, 3, 30, 449, 0, 0, 448, // S_TROO_RUN5
        0, 2, 3, 30, 450, 0, 0, 449, // S_TROO_RUN6
        0, 3, 3, 30, 451, 0, 0, 450, // S_TROO_RUN7
        0, 3, 3, 30, 444, 0, 0, 451, // S_TROO_RUN8
        0, 4, 8, 31, 453, 0, 0, 452, // S_TROO_ATK1
        0, 5, 8, 31, 454, 0, 0, 453, // S_TROO_ATK2
        0, 6, 6, 53, 444, 0, 0, 454, // S_TROO_ATK3
        0, 7, 2, 0, 456, 0, 0, 455, // S_TROO_PAIN
        0, 7, 2, 25, 444, 0, 0, 456, // S_TROO_PAIN2
        0, 8, 8, 0, 458, 0, 0, 457, // S_TROO_DIE1
        0, 9, 8, 33, 459, 0, 0, 458, // S_TROO_DIE2
        0, 10, 6, 0, 460, 0, 0, 459, // S_TROO_DIE3
        0, 11, 6, 27, 461, 0, 0, 460, // S_TROO_DIE4
        0, 12, -1, 0, 0, 0, 0, 461, // S_TROO_DIE5
        0, 13, 5, 0, 463, 0, 0, 462, // S_TROO_XDIE1
        0, 14, 5, 28, 464, 0, 0, 463, // S_TROO_XDIE2
        0, 15, 5, 0, 465, 0, 0, 464, // S_TROO_XDIE3
        0, 16, 5, 27, 466, 0, 0, 465, // S_TROO_XDIE4
        0, 17, 5, 0, 467, 0, 0, 466, // S_TROO_XDIE5
        0, 18, 5, 0, 468, 0, 0, 467, // S_TROO_XDIE6
        0, 19, 5, 0, 469, 0, 0, 468, // S_TROO_XDIE7
        0, 20, -1, 0, 0, 0, 0, 469, // S_TROO_XDIE8
        0, 12, 8, 0, 471, 0, 0, 470, // S_TROO_RAISE1
        0, 11, 8, 0, 472, 0, 0, 471, // S_TROO_RAISE2
        0, 10, 6, 0, 473, 0, 0, 472, // S_TROO_RAISE3
        0, 9, 6, 0, 474, 0, 0, 473, // S_TROO_RAISE4
        0, 8, 6, 0, 444, 0, 0, 474, // S_TROO_RAISE5
        39, 0, 10, 29, 476, 0, 0, 475, // S_SARG_STND
        39, 1, 10, 29, 475, 0, 0, 476, // S_SARG_STND2
        39, 0, 2, 30, 478, 0, 0, 477, // S_SARG_RUN1
        39, 0, 2, 30, 479, 0, 0, 478, // S_SARG_RUN2
        39, 1, 2, 30, 480, 0, 0, 479, // S_SARG_RUN3
        39, 1, 2, 30, 481, 0, 0, 480, // S_SARG_RUN4
        39, 2, 2, 30, 482, 0, 0, 481, // S_SARG_RUN5
        39, 2, 2, 30, 483, 0, 0, 482, // S_SARG_RUN6
        39, 3, 2, 30, 484, 0, 0, 483, // S_SARG_RUN7
        39, 3, 2, 30, 477, 0, 0, 484, // S_SARG_RUN8
        39, 4, 8, 31, 486, 0, 0, 485, // S_SARG_ATK1
        39, 5, 8, 31, 487, 0, 0, 486, // S_SARG_ATK2
        39, 6, 8, 54, 477, 0, 0, 487, // S_SARG_ATK3
        39, 7, 2, 0, 489, 0, 0, 488, // S_SARG_PAIN
        39, 7, 2, 25, 477, 0, 0, 489, // S_SARG_PAIN2
        39, 8, 8, 0, 491, 0, 0, 490, // S_SARG_DIE1
        39, 9, 8, 33, 492, 0, 0, 491, // S_SARG_DIE2
        39, 10, 4, 0, 493, 0, 0, 492, // S_SARG_DIE3
        39, 11, 4, 27, 494, 0, 0, 493, // S_SARG_DIE4
        39, 12, 4, 0, 495, 0, 0, 494, // S_SARG_DIE5
        39, 13, -1, 0, 0, 0, 0, 495, // S_SARG_DIE6
        39, 13, 5, 0, 497, 0, 0, 496, // S_SARG_RAISE1
        39, 12, 5, 0, 498, 0, 0, 497, // S_SARG_RAISE2
        39, 11, 5, 0, 499, 0, 0, 498, // S_SARG_RAISE3
        39, 10, 5, 0, 500, 0, 0, 499, // S_SARG_RAISE4
        39, 9, 5, 0, 501, 0, 0, 500, // S_SARG_RAISE5
        39, 8, 5, 0, 477, 0, 0, 501, // S_SARG_RAISE6
        40, 0, 10, 29, 502, 0, 0, 502, // S_HEAD_STND
        40, 0, 3, 30, 503, 0, 0, 503, // S_HEAD_RUN1
        40, 1, 5, 31, 505, 0, 0, 504, // S_HEAD_ATK1
        40, 2, 5, 31, 506, 0, 0, 505, // S_HEAD_ATK2
        40, 32771, 5, 55, 503, 0, 0, 506, // S_HEAD_ATK3
        40, 4, 3, 0, 508, 0, 0, 507, // S_HEAD_PAIN
        40, 4, 3, 25, 509, 0, 0, 508, // S_HEAD_PAIN2
        40, 5, 6, 0, 503, 0, 0, 509, // S_HEAD_PAIN3
        40, 6, 8, 0, 511, 0, 0, 510, // S_HEAD_DIE1
        40, 7, 8, 33, 512, 0, 0, 511, // S_HEAD_DIE2
        40, 8, 8, 0, 513, 0, 0, 512, // S_HEAD_DIE3
        40, 9, 8, 0, 514, 0, 0, 513, // S_HEAD_DIE4
        40, 10, 8, 27, 515, 0, 0, 514, // S_HEAD_DIE5
        40, 11, -1, 0, 0, 0, 0, 515, // S_HEAD_DIE6
        40, 11, 8, 0, 517, 0, 0, 516, // S_HEAD_RAISE1
        40, 10, 8, 0, 518, 0, 0, 517, // S_HEAD_RAISE2
        40, 9, 8, 0, 519, 0, 0, 518, // S_HEAD_RAISE3
        40, 8, 8, 0, 520, 0, 0, 519, // S_HEAD_RAISE4
        40, 7, 8, 0, 521, 0, 0, 520, // S_HEAD_RAISE5
        40, 6, 8, 0, 503, 0, 0, 521, // S_HEAD_RAISE6
        41, 32768, 4, 0, 523, 0, 0, 522, // S_BRBALL1
        41, 32769, 4, 0, 522, 0, 0, 523, // S_BRBALL2
        41, 32770, 6, 0, 525, 0, 0, 524, // S_BRBALLX1
        41, 32771, 6, 0, 526, 0, 0, 525, // S_BRBALLX2
        41, 32772, 6, 0, 0, 0, 0, 526, // S_BRBALLX3
        42, 0, 10, 29, 528, 0, 0, 527, // S_BOSS_STND
        42, 1, 10, 29, 527, 0, 0, 528, // S_BOSS_STND2
        42, 0, 3, 30, 530, 0, 0, 529, // S_BOSS_RUN1
        42, 0, 3, 30, 531, 0, 0, 530, // S_BOSS_RUN2
        42, 1, 3, 30, 532, 0, 0, 531, // S_BOSS_RUN3
        42, 1, 3, 30, 533, 0, 0, 532, // S_BOSS_RUN4
        42, 2, 3, 30, 534, 0, 0, 533, // S_BOSS_RUN5
        42, 2, 3, 30, 535, 0, 0, 534, // S_BOSS_RUN6
        42, 3, 3, 30, 536, 0, 0, 535, // S_BOSS_RUN7
        42, 3, 3, 30, 529, 0, 0, 536, // S_BOSS_RUN8
        42, 4, 8, 31, 538, 0, 0, 537, // S_BOSS_ATK1
        42, 5, 8, 31, 539, 0, 0, 538, // S_BOSS_ATK2
        42, 6, 8, 56, 529, 0, 0, 539, // S_BOSS_ATK3
        42, 7, 2, 0, 541, 0, 0, 540, // S_BOSS_PAIN
        42, 7, 2, 25, 529, 0, 0, 541, // S_BOSS_PAIN2
        42, 8, 8, 0, 543, 0, 0, 542, // S_BOSS_DIE1
        42, 9, 8, 33, 544, 0, 0, 543, // S_BOSS_DIE2
        42, 10, 8, 0, 545, 0, 0, 544, // S_BOSS_DIE3
        42, 11, 8, 27, 546, 0, 0, 545, // S_BOSS_DIE4
        42, 12, 8, 0, 547, 0, 0, 546, // S_BOSS_DIE5
        42, 13, 8, 0, 548, 0, 0, 547, // S_BOSS_DIE6
        42, 14, -1, 50, 0, 0, 0, 548, // S_BOSS_DIE7
        42, 14, 8, 0, 550, 0, 0, 549, // S_BOSS_RAISE1
        42, 13, 8, 0, 551, 0, 0, 550, // S_BOSS_RAISE2
        42, 12, 8, 0, 552, 0, 0, 551, // S_BOSS_RAISE3
        42, 11, 8, 0, 553, 0, 0, 552, // S_BOSS_RAISE4
        42, 10, 8, 0, 554, 0, 0, 553, // S_BOSS_RAISE5
        42, 9, 8, 0, 555, 0, 0, 554, // S_BOSS_RAISE6
        42, 8, 8, 0, 529, 0, 0, 555, // S_BOSS_RAISE7
        43, 0, 10, 29, 557, 0, 0, 556, // S_BOS2_STND
        43, 1, 10, 29, 556, 0, 0, 557, // S_BOS2_STND2
        43, 0, 3, 30, 559, 0, 0, 558, // S_BOS2_RUN1
        43, 0, 3, 30, 560, 0, 0, 559, // S_BOS2_RUN2
        43, 1, 3, 30, 561, 0, 0, 560, // S_BOS2_RUN3
        43, 1, 3, 30, 562, 0, 0, 561, // S_BOS2_RUN4
        43, 2, 3, 30, 563, 0, 0, 562, // S_BOS2_RUN5
        43, 2, 3, 30, 564, 0, 0, 563, // S_BOS2_RUN6
        43, 3, 3, 30, 565, 0, 0, 564, // S_BOS2_RUN7
        43, 3, 3, 30, 558, 0, 0, 565, // S_BOS2_RUN8
        43, 4, 8, 31, 567, 0, 0, 566, // S_BOS2_ATK1
        43, 5, 8, 31, 568, 0, 0, 567, // S_BOS2_ATK2
        43, 6, 8, 56, 558, 0, 0, 568, // S_BOS2_ATK3
        43, 7, 2, 0, 570, 0, 0, 569, // S_BOS2_PAIN
        43, 7, 2, 25, 558, 0, 0, 570, // S_BOS2_PAIN2
        43, 8, 8, 0, 572, 0, 0, 571, // S_BOS2_DIE1
        43, 9, 8, 33, 573, 0, 0, 572, // S_BOS2_DIE2
        43, 10, 8, 0, 574, 0, 0, 573, // S_BOS2_DIE3
        43, 11, 8, 27, 575, 0, 0, 574, // S_BOS2_DIE4
        43, 12, 8, 0, 576, 0, 0, 575, // S_BOS2_DIE5
        43, 13, 8, 0, 577, 0, 0, 576, // S_BOS2_DIE6
        43, 14, -1, 0, 0, 0, 0, 577, // S_BOS2_DIE7
        43, 14, 8, 0, 579, 0, 0, 578, // S_BOS2_RAISE1
        43, 13, 8, 0, 580, 0, 0, 579, // S_BOS2_RAISE2
        43, 12, 8, 0, 581, 0, 0, 580, // S_BOS2_RAISE3
        43, 11, 8, 0, 582, 0, 0, 581, // S_BOS2_RAISE4
        43, 10, 8, 0, 583, 0, 0, 582, // S_BOS2_RAISE5
        43, 9, 8, 0, 584, 0, 0, 583, // S_BOS2_RAISE6
        43, 8, 8, 0, 558, 0, 0, 584, // S_BOS2_RAISE7
        44, 32768, 10, 29, 586, 0, 0, 585, // S_SKULL_STND
        44, 32769, 10, 29, 585, 0, 0, 586, // S_SKULL_STND2
        44, 32768, 6, 30, 588, 0, 0, 587, // S_SKULL_RUN1
        44, 32769, 6, 30, 587, 0, 0, 588, // S_SKULL_RUN2
        44, 32770, 10, 31, 590, 0, 0, 589, // S_SKULL_ATK1
        44, 32771, 4, 57, 591, 0, 0, 590, // S_SKULL_ATK2
        44, 32770, 4, 0, 592, 0, 0, 591, // S_SKULL_ATK3
        44, 32771, 4, 0, 591, 0, 0, 592, // S_SKULL_ATK4
        44, 32772, 3, 0, 594, 0, 0, 593, // S_SKULL_PAIN
        44, 32772, 3, 25, 587, 0, 0, 594, // S_SKULL_PAIN2
        44, 32773, 6, 0, 596, 0, 0, 595, // S_SKULL_DIE1
        44, 32774, 6, 33, 597, 0, 0, 596, // S_SKULL_DIE2
        44, 32775, 6, 0, 598, 0, 0, 597, // S_SKULL_DIE3
        44, 32776, 6, 27, 599, 0, 0, 598, // S_SKULL_DIE4
        44, 9, 6, 0, 600, 0, 0, 599, // S_SKULL_DIE5
        44, 10, 6, 0, 0, 0, 0, 600, // S_SKULL_DIE6
        45, 0, 10, 29, 602, 0, 0, 601, // S_SPID_STND
        45, 1, 10, 29, 601, 0, 0, 602, // S_SPID_STND2
        45, 0, 3, 58, 604, 0, 0, 603, // S_SPID_RUN1
        45, 0, 3, 30, 605, 0, 0, 604, // S_SPID_RUN2
        45, 1, 3, 30, 606, 0, 0, 605, // S_SPID_RUN3
        45, 1, 3, 30, 607, 0, 0, 606, // S_SPID_RUN4
        45, 2, 3, 58, 608, 0, 0, 607, // S_SPID_RUN5
        45, 2, 3, 30, 609, 0, 0, 608, // S_SPID_RUN6
        45, 3, 3, 30, 610, 0, 0, 609, // S_SPID_RUN7
        45, 3, 3, 30, 611, 0, 0, 610, // S_SPID_RUN8
        45, 4, 3, 58, 612, 0, 0, 611, // S_SPID_RUN9
        45, 4, 3, 30, 613, 0, 0, 612, // S_SPID_RUN10
        45, 5, 3, 30, 614, 0, 0, 613, // S_SPID_RUN11
        45, 5, 3, 30, 603, 0, 0, 614, // S_SPID_RUN12
        45, 32768, 20, 31, 616, 0, 0, 615, // S_SPID_ATK1
        45, 32774, 4, 34, 617, 0, 0, 616, // S_SPID_ATK2
        45, 32775, 4, 34, 618, 0, 0, 617, // S_SPID_ATK3
        45, 32775, 1, 59, 616, 0, 0, 618, // S_SPID_ATK4
        45, 8, 3, 0, 620, 0, 0, 619, // S_SPID_PAIN
        45, 8, 3, 25, 603, 0, 0, 620, // S_SPID_PAIN2
        45, 9, 20, 33, 622, 0, 0, 621, // S_SPID_DIE1
        45, 10, 10, 27, 623, 0, 0, 622, // S_SPID_DIE2
        45, 11, 10, 0, 624, 0, 0, 623, // S_SPID_DIE3
        45, 12, 10, 0, 625, 0, 0, 624, // S_SPID_DIE4
        45, 13, 10, 0, 626, 0, 0, 625, // S_SPID_DIE5
        45, 14, 10, 0, 627, 0, 0, 626, // S_SPID_DIE6
        45, 15, 10, 0, 628, 0, 0, 627, // S_SPID_DIE7
        45, 16, 10, 0, 629, 0, 0, 628, // S_SPID_DIE8
        45, 17, 10, 0, 630, 0, 0, 629, // S_SPID_DIE9
        45, 18, 30, 0, 631, 0, 0, 630, // S_SPID_DIE10
        45, 18, -1, 50, 0, 0, 0, 631, // S_SPID_DIE11
        46, 0, 10, 29, 633, 0, 0, 632, // S_BSPI_STND
        46, 1, 10, 29, 632, 0, 0, 633, // S_BSPI_STND2
        46, 0, 20, 0, 635, 0, 0, 634, // S_BSPI_SIGHT
        46, 0, 3, 60, 636, 0, 0, 635, // S_BSPI_RUN1
        46, 0, 3, 30, 637, 0, 0, 636, // S_BSPI_RUN2
        46, 1, 3, 30, 638, 0, 0, 637, // S_BSPI_RUN3
        46, 1, 3, 30, 639, 0, 0, 638, // S_BSPI_RUN4
        46, 2, 3, 30, 640, 0, 0, 639, // S_BSPI_RUN5
        46, 2, 3, 30, 641, 0, 0, 640, // S_BSPI_RUN6
        46, 3, 3, 60, 642, 0, 0, 641, // S_BSPI_RUN7
        46, 3, 3, 30, 643, 0, 0, 642, // S_BSPI_RUN8
        46, 4, 3, 30, 644, 0, 0, 643, // S_BSPI_RUN9
        46, 4, 3, 30, 645, 0, 0, 644, // S_BSPI_RUN10
        46, 5, 3, 30, 646, 0, 0, 645, // S_BSPI_RUN11
        46, 5, 3, 30, 635, 0, 0, 646, // S_BSPI_RUN12
        46, 32768, 20, 31, 648, 0, 0, 647, // S_BSPI_ATK1
        46, 32774, 4, 61, 649, 0, 0, 648, // S_BSPI_ATK2
        46, 32775, 4, 0, 650, 0, 0, 649, // S_BSPI_ATK3
        46, 32775, 1, 59, 648, 0, 0, 650, // S_BSPI_ATK4
        46, 8, 3, 0, 652, 0, 0, 651, // S_BSPI_PAIN
        46, 8, 3, 25, 635, 0, 0, 652, // S_BSPI_PAIN2
        46, 9, 20, 33, 654, 0, 0, 653, // S_BSPI_DIE1
        46, 10, 7, 27, 655, 0, 0, 654, // S_BSPI_DIE2
        46, 11, 7, 0, 656, 0, 0, 655, // S_BSPI_DIE3
        46, 12, 7, 0, 657, 0, 0, 656, // S_BSPI_DIE4
        46, 13, 7, 0, 658, 0, 0, 657, // S_BSPI_DIE5
        46, 14, 7, 0, 659, 0, 0, 658, // S_BSPI_DIE6
        46, 15, -1, 50, 0, 0, 0, 659, // S_BSPI_DIE7
        46, 15, 5, 0, 661, 0, 0, 660, // S_BSPI_RAISE1
        46, 14, 5, 0, 662, 0, 0, 661, // S_BSPI_RAISE2
        46, 13, 5, 0, 663, 0, 0, 662, // S_BSPI_RAISE3
        46, 12, 5, 0, 664, 0, 0, 663, // S_BSPI_RAISE4
        46, 11, 5, 0, 665, 0, 0, 664, // S_BSPI_RAISE5
        46, 10, 5, 0, 666, 0, 0, 665, // S_BSPI_RAISE6
        46, 9, 5, 0, 635, 0, 0, 666, // S_BSPI_RAISE7
        47, 32768, 5, 0, 668, 0, 0, 667, // S_ARACH_PLAZ
        47, 32769, 5, 0, 667, 0, 0, 668, // S_ARACH_PLAZ2
        48, 32768, 5, 0, 670, 0, 0, 669, // S_ARACH_PLEX
        48, 32769, 5, 0, 671, 0, 0, 670, // S_ARACH_PLEX2
        48, 32770, 5, 0, 672, 0, 0, 671, // S_ARACH_PLEX3
        48, 32771, 5, 0, 673, 0, 0, 672, // S_ARACH_PLEX4
        48, 32772, 5, 0, 0, 0, 0, 673, // S_ARACH_PLEX5
        49, 0, 10, 29, 675, 0, 0, 674, // S_CYBER_STND
        49, 1, 10, 29, 674, 0, 0, 675, // S_CYBER_STND2
        49, 0, 3, 62, 677, 0, 0, 676, // S_CYBER_RUN1
        49, 0, 3, 30, 678, 0, 0, 677, // S_CYBER_RUN2
        49, 1, 3, 30, 679, 0, 0, 678, // S_CYBER_RUN3
        49, 1, 3, 30, 680, 0, 0, 679, // S_CYBER_RUN4
        49, 2, 3, 30, 681, 0, 0, 680, // S_CYBER_RUN5
        49, 2, 3, 30, 682, 0, 0, 681, // S_CYBER_RUN6
        49, 3, 3, 58, 683, 0, 0, 682, // S_CYBER_RUN7
        49, 3, 3, 30, 676, 0, 0, 683, // S_CYBER_RUN8
        49, 4, 6, 31, 685, 0, 0, 684, // S_CYBER_ATK1
        49, 5, 12, 63, 686, 0, 0, 685, // S_CYBER_ATK2
        49, 4, 12, 31, 687, 0, 0, 686, // S_CYBER_ATK3
        49, 5, 12, 63, 688, 0, 0, 687, // S_CYBER_ATK4
        49, 4, 12, 31, 689, 0, 0, 688, // S_CYBER_ATK5
        49, 5, 12, 63, 676, 0, 0, 689, // S_CYBER_ATK6
        49, 6, 10, 25, 676, 0, 0, 690, // S_CYBER_PAIN
        49, 7, 10, 0, 692, 0, 0, 691, // S_CYBER_DIE1
        49, 8, 10, 33, 693, 0, 0, 692, // S_CYBER_DIE2
        49, 9, 10, 0, 694, 0, 0, 693, // S_CYBER_DIE3
        49, 10, 10, 0, 695, 0, 0, 694, // S_CYBER_DIE4
        49, 11, 10, 0, 696, 0, 0, 695, // S_CYBER_DIE5
        49, 12, 10, 27, 697, 0, 0, 696, // S_CYBER_DIE6
        49, 13, 10, 0, 698, 0, 0, 697, // S_CYBER_DIE7
        49, 14, 10, 0, 699, 0, 0, 698, // S_CYBER_DIE8
        49, 15, 30, 0, 700, 0, 0, 699, // S_CYBER_DIE9
        49, 15, -1, 50, 0, 0, 0, 700, // S_CYBER_DIE10
        50, 0, 10, 29, 701, 0, 0, 701, // S_PAIN_STND
        50, 0, 3, 30, 703, 0, 0, 702, // S_PAIN_RUN1
        50, 0, 3, 30, 704, 0, 0, 703, // S_PAIN_RUN2
        50, 1, 3, 30, 705, 0, 0, 704, // S_PAIN_RUN3
        50, 1, 3, 30, 706, 0, 0, 705, // S_PAIN_RUN4
        50, 2, 3, 30, 707, 0, 0, 706, // S_PAIN_RUN5
        50, 2, 3, 30, 702, 0, 0, 707, // S_PAIN_RUN6
        50, 3, 5, 31, 709, 0, 0, 708, // S_PAIN_ATK1
        50, 4, 5, 31, 710, 0, 0, 709, // S_PAIN_ATK2
        50, 32773, 5, 31, 711, 0, 0, 710, // S_PAIN_ATK3
        50, 32773, 0, 64, 702, 0, 0, 711, // S_PAIN_ATK4
        50, 6, 6, 0, 713, 0, 0, 712, // S_PAIN_PAIN
        50, 6, 6, 25, 702, 0, 0, 713, // S_PAIN_PAIN2
        50, 32775, 8, 0, 715, 0, 0, 714, // S_PAIN_DIE1
        50, 32776, 8, 33, 716, 0, 0, 715, // S_PAIN_DIE2
        50, 32777, 8, 0, 717, 0, 0, 716, // S_PAIN_DIE3
        50, 32778, 8, 0, 718, 0, 0, 717, // S_PAIN_DIE4
        50, 32779, 8, 65, 719, 0, 0, 718, // S_PAIN_DIE5
        50, 32780, 8, 0, 0, 0, 0, 719, // S_PAIN_DIE6
        50, 12, 8, 0, 721, 0, 0, 720, // S_PAIN_RAISE1
        50, 11, 8, 0, 722, 0, 0, 721, // S_PAIN_RAISE2
        50, 10, 8, 0, 723, 0, 0, 722, // S_PAIN_RAISE3
        50, 9, 8, 0, 724, 0, 0, 723, // S_PAIN_RAISE4
        50, 8, 8, 0, 725, 0, 0, 724, // S_PAIN_RAISE5
        50, 7, 8, 0, 702, 0, 0, 725, // S_PAIN_RAISE6
        51, 0, 10, 29, 727, 0, 0, 726, // S_SSWV_STND
        51, 1, 10, 29, 726, 0, 0, 727, // S_SSWV_STND2
        51, 0, 3, 30, 729, 0, 0, 728, // S_SSWV_RUN1
        51, 0, 3, 30, 730, 0, 0, 729, // S_SSWV_RUN2
        51, 1, 3, 30, 731, 0, 0, 730, // S_SSWV_RUN3
        51, 1, 3, 30, 732, 0, 0, 731, // S_SSWV_RUN4
        51, 2, 3, 30, 733, 0, 0, 732, // S_SSWV_RUN5
        51, 2, 3, 30, 734, 0, 0, 733, // S_SSWV_RUN6
        51, 3, 3, 30, 735, 0, 0, 734, // S_SSWV_RUN7
        51, 3, 3, 30, 728, 0, 0, 735, // S_SSWV_RUN8
        51, 4, 10, 31, 737, 0, 0, 736, // S_SSWV_ATK1
        51, 5, 10, 31, 738, 0, 0, 737, // S_SSWV_ATK2
        51, 32774, 4, 51, 739, 0, 0, 738, // S_SSWV_ATK3
        51, 5, 6, 31, 740, 0, 0, 739, // S_SSWV_ATK4
        51, 32774, 4, 51, 741, 0, 0, 740, // S_SSWV_ATK5
        51, 5, 1, 52, 737, 0, 0, 741, // S_SSWV_ATK6
        51, 7, 3, 0, 743, 0, 0, 742, // S_SSWV_PAIN
        51, 7, 3, 25, 728, 0, 0, 743, // S_SSWV_PAIN2
        51, 8, 5, 0, 745, 0, 0, 744, // S_SSWV_DIE1
        51, 9, 5, 33, 746, 0, 0, 745, // S_SSWV_DIE2
        51, 10, 5, 27, 747, 0, 0, 746, // S_SSWV_DIE3
        51, 11, 5, 0, 748, 0, 0, 747, // S_SSWV_DIE4
        51, 12, -1, 0, 0, 0, 0, 748, // S_SSWV_DIE5
        51, 13, 5, 0, 750, 0, 0, 749, // S_SSWV_XDIE1
        51, 14, 5, 28, 751, 0, 0, 750, // S_SSWV_XDIE2
        51, 15, 5, 27, 752, 0, 0, 751, // S_SSWV_XDIE3
        51, 16, 5, 0, 753, 0, 0, 752, // S_SSWV_XDIE4
        51, 17, 5, 0, 754, 0, 0, 753, // S_SSWV_XDIE5
        51, 18, 5, 0, 755, 0, 0, 754, // S_SSWV_XDIE6
        51, 19, 5, 0, 756, 0, 0, 755, // S_SSWV_XDIE7
        51, 20, 5, 0, 757, 0, 0, 756, // S_SSWV_XDIE8
        51, 21, -1, 0, 0, 0, 0, 757, // S_SSWV_XDIE9
        51, 12, 5, 0, 759, 0, 0, 758, // S_SSWV_RAISE1
        51, 11, 5, 0, 760, 0, 0, 759, // S_SSWV_RAISE2
        51, 10, 5, 0, 761, 0, 0, 760, // S_SSWV_RAISE3
        51, 9, 5, 0, 762, 0, 0, 761, // S_SSWV_RAISE4
        51, 8, 5, 0, 728, 0, 0, 762, // S_SSWV_RAISE5
        52, 0, -1, 0, 763, 0, 0, 763, // S_KEENSTND
        52, 0, 6, 0, 765, 0, 0, 764, // S_COMMKEEN
        52, 1, 6, 0, 766, 0, 0, 765, // S_COMMKEEN2
        52, 2, 6, 33, 767, 0, 0, 766, // S_COMMKEEN3
        52, 3, 6, 0, 768, 0, 0, 767, // S_COMMKEEN4
        52, 4, 6, 0, 769, 0, 0, 768, // S_COMMKEEN5
        52, 5, 6, 0, 770, 0, 0, 769, // S_COMMKEEN6
        52, 6, 6, 0, 771, 0, 0, 770, // S_COMMKEEN7
        52, 7, 6, 0, 772, 0, 0, 771, // S_COMMKEEN8
        52, 8, 6, 0, 773, 0, 0, 772, // S_COMMKEEN9
        52, 9, 6, 0, 774, 0, 0, 773, // S_COMMKEEN10
        52, 10, 6, 66, 775, 0, 0, 774, // S_COMMKEEN11
        52, 11, -1, 0, 0, 0, 0, 775, // S_COMMKEEN12
        52, 12, 4, 0, 777, 0, 0, 776, // S_KEENPAIN
        52, 12, 8, 25, 763, 0, 0, 777, // S_KEENPAIN2
        53, 0, -1, 0, 0, 0, 0, 778, // S_BRAIN
        53, 1, 36, 67, 778, 0, 0, 779, // S_BRAIN_PAIN
        53, 0, 100, 68, 781, 0, 0, 780, // S_BRAIN_DIE1
        53, 0, 10, 0, 782, 0, 0, 781, // S_BRAIN_DIE2
        53, 0, 10, 0, 783, 0, 0, 782, // S_BRAIN_DIE3
        53, 0, -1, 69, 0, 0, 0, 783, // S_BRAIN_DIE4
        51, 0, 10, 29, 784, 0, 0, 784, // S_BRAINEYE
        51, 0, 181, 70, 786, 0, 0, 785, // S_BRAINEYESEE
        51, 0, 150, 71, 786, 0, 0, 786, // S_BRAINEYE1
        54, 32768, 3, 72, 788, 0, 0, 787, // S_SPAWN1
        54, 32769, 3, 73, 789, 0, 0, 788, // S_SPAWN2
        54, 32770, 3, 73, 790, 0, 0, 789, // S_SPAWN3
        54, 32771, 3, 73, 787, 0, 0, 790, // S_SPAWN4
        32, 32768, 4, 40, 792, 0, 0, 791, // S_SPAWNFIRE1
        32, 32769, 4, 40, 793, 0, 0, 792, // S_SPAWNFIRE2
        32, 32770, 4, 40, 794, 0, 0, 793, // S_SPAWNFIRE3
        32, 32771, 4, 40, 795, 0, 0, 794, // S_SPAWNFIRE4
        32, 32772, 4, 40, 796, 0, 0, 795, // S_SPAWNFIRE5
        32, 32773, 4, 40, 797, 0, 0, 796, // S_SPAWNFIRE6
        32, 32774, 4, 40, 798, 0, 0, 797, // S_SPAWNFIRE7
        32, 32775, 4, 40, 0, 0, 0, 798, // S_SPAWNFIRE8
        22, 32769, 10, 0, 800, 0, 0, 799, // S_BRAINEXPLODE1
        22, 32770, 10, 0, 801, 0, 0, 800, // S_BRAINEXPLODE2
        22, 32771, 10, 74, 0, 0, 0, 801, // S_BRAINEXPLODE3
        55, 0, 6, 0, 803, 0, 0, 802, // S_ARM1
        55, 32769, 7, 0, 802, 0, 0, 803, // S_ARM1A
        56, 0, 6, 0, 805, 0, 0, 804, // S_ARM2
        56, 32769, 6, 0, 804, 0, 0, 805, // S_ARM2A
        57, 0, 6, 0, 807, 0, 0, 806, // S_BAR1
        57, 1, 6, 0, 806, 0, 0, 807, // S_BAR2
        58, 32768, 5, 0, 809, 0, 0, 808, // S_BEXP
        58, 32769, 5, 33, 810, 0, 0, 809, // S_BEXP2
        58, 32770, 5, 0, 811, 0, 0, 810, // S_BEXP3
        58, 32771, 10, 24, 812, 0, 0, 811, // S_BEXP4
        58, 32772, 10, 0, 0, 0, 0, 812, // S_BEXP5
        59, 32768, 4, 0, 814, 0, 0, 813, // S_BBAR1
        59, 32769, 4, 0, 815, 0, 0, 814, // S_BBAR2
        59, 32770, 4, 0, 813, 0, 0, 815, // S_BBAR3
        60, 0, 6, 0, 817, 0, 0, 816, // S_BON1
        60, 1, 6, 0, 818, 0, 0, 817, // S_BON1A
        60, 2, 6, 0, 819, 0, 0, 818, // S_BON1B
        60, 3, 6, 0, 820, 0, 0, 819, // S_BON1C
        60, 2, 6, 0, 821, 0, 0, 820, // S_BON1D
        60, 1, 6, 0, 816, 0, 0, 821, // S_BON1E
        61, 0, 6, 0, 823, 0, 0, 822, // S_BON2
        61, 1, 6, 0, 824, 0, 0, 823, // S_BON2A
        61, 2, 6, 0, 825, 0, 0, 824, // S_BON2B
        61, 3, 6, 0, 826, 0, 0, 825, // S_BON2C
        61, 2, 6, 0, 827, 0, 0, 826, // S_BON2D
        61, 1, 6, 0, 822, 0, 0, 827, // S_BON2E
        62, 0, 10, 0, 829, 0, 0, 828, // S_BKEY
        62, 32769, 10, 0, 828, 0, 0, 829, // S_BKEY2
        63, 0, 10, 0, 831, 0, 0, 830, // S_RKEY
        63, 32769, 10, 0, 830, 0, 0, 831, // S_RKEY2
        64, 0, 10, 0, 833, 0, 0, 832, // S_YKEY
        64, 32769, 10, 0, 832, 0, 0, 833, // S_YKEY2
        65, 0, 10, 0, 835, 0, 0, 834, // S_BSKULL
        65, 32769, 10, 0, 834, 0, 0, 835, // S_BSKULL2
        66, 0, 10, 0, 837, 0, 0, 836, // S_RSKULL
        66, 32769, 10, 0, 836, 0, 0, 837, // S_RSKULL2
        67, 0, 10, 0, 839, 0, 0, 838, // S_YSKULL
        67, 32769, 10, 0, 838, 0, 0, 839, // S_YSKULL2
        68, 0, -1, 0, 0, 0, 0, 840, // S_STIM
        69, 0, -1, 0, 0, 0, 0, 841, // S_MEDI
        70, 32768, 6, 0, 843, 0, 0, 842, // S_SOUL
        70, 32769, 6, 0, 844, 0, 0, 843, // S_SOUL2
        70, 32770, 6, 0, 845, 0, 0, 844, // S_SOUL3
        70, 32771, 6, 0, 846, 0, 0, 845, // S_SOUL4
        70, 32770, 6, 0, 847, 0, 0, 846, // S_SOUL5
        70, 32769, 6, 0, 842, 0, 0, 847, // S_SOUL6
        71, 32768, 6, 0, 849, 0, 0, 848, // S_PINV
        71, 32769, 6, 0, 850, 0, 0, 849, // S_PINV2
        71, 32770, 6, 0, 851, 0, 0, 850, // S_PINV3
        71, 32771, 6, 0, 848, 0, 0, 851, // S_PINV4
        72, 32768, -1, 0, 0, 0, 0, 852, // S_PSTR
        73, 32768, 6, 0, 854, 0, 0, 853, // S_PINS
        73, 32769, 6, 0, 855, 0, 0, 854, // S_PINS2
        73, 32770, 6, 0, 856, 0, 0, 855, // S_PINS3
        73, 32771, 6, 0, 853, 0, 0, 856, // S_PINS4
        74, 32768, 6, 0, 858, 0, 0, 857, // S_MEGA
        74, 32769, 6, 0, 859, 0, 0, 858, // S_MEGA2
        74, 32770, 6, 0, 860, 0, 0, 859, // S_MEGA3
        74, 32771, 6, 0, 857, 0, 0, 860, // S_MEGA4
        75, 32768, -1, 0, 0, 0, 0, 861, // S_SUIT
        76, 32768, 6, 0, 863, 0, 0, 862, // S_PMAP
        76, 32769, 6, 0, 864, 0, 0, 863, // S_PMAP2
        76, 32770, 6, 0, 865, 0, 0, 864, // S_PMAP3
        76, 32771, 6, 0, 866, 0, 0, 865, // S_PMAP4
        76, 32770, 6, 0, 867, 0, 0, 866, // S_PMAP5
        76, 32769, 6, 0, 862, 0, 0, 867, // S_PMAP6
        77, 32768, 6, 0, 869, 0, 0, 868, // S_PVIS
        77, 1, 6, 0, 868, 0, 0, 869, // S_PVIS2
        78, 0, -1, 0, 0, 0, 0, 870, // S_CLIP
        79, 0, -1, 0, 0, 0, 0, 871, // S_AMMO
        80, 0, -1, 0, 0, 0, 0, 872, // S_ROCK
        81, 0, -1, 0, 0, 0, 0, 873, // S_BROK
        82, 0, -1, 0, 0, 0, 0, 874, // S_CELL
        83, 0, -1, 0, 0, 0, 0, 875, // S_CELP
        84, 0, -1, 0, 0, 0, 0, 876, // S_SHEL
        85, 0, -1, 0, 0, 0, 0, 877, // S_SBOX
        86, 0, -1, 0, 0, 0, 0, 878, // S_BPAK
        87, 0, -1, 0, 0, 0, 0, 879, // S_BFUG
        88, 0, -1, 0, 0, 0, 0, 880, // S_MGUN
        89, 0, -1, 0, 0, 0, 0, 881, // S_CSAW
        90, 0, -1, 0, 0, 0, 0, 882, // S_LAUN
        91, 0, -1, 0, 0, 0, 0, 883, // S_PLAS
        92, 0, -1, 0, 0, 0, 0, 884, // S_SHOT
        93, 0, -1, 0, 0, 0, 0, 885, // S_SHOT2
        94, 32768, -1, 0, 0, 0, 0, 886, // S_COLU
        95, 0, -1, 0, 0, 0, 0, 887, // S_STALAG
        96, 0, 10, 0, 889, 0, 0, 888, // S_BLOODYTWITCH
        96, 1, 15, 0, 890, 0, 0, 889, // S_BLOODYTWITCH2
        96, 2, 8, 0, 891, 0, 0, 890, // S_BLOODYTWITCH3
        96, 1, 6, 0, 888, 0, 0, 891, // S_BLOODYTWITCH4
        28, 13, -1, 0, 0, 0, 0, 892, // S_DEADTORSO
        28, 18, -1, 0, 0, 0, 0, 893, // S_DEADBOTTOM
        97, 0, -1, 0, 0, 0, 0, 894, // S_HEADSONSTICK
        98, 0, -1, 0, 0, 0, 0, 895, // S_GIBS
        99, 0, -1, 0, 0, 0, 0, 896, // S_HEADONASTICK
        100, 32768, 6, 0, 898, 0, 0, 897, // S_HEADCANDLES
        100, 32769, 6, 0, 897, 0, 0, 898, // S_HEADCANDLES2
        101, 0, -1, 0, 0, 0, 0, 899, // S_DEADSTICK
        102, 0, 6, 0, 901, 0, 0, 900, // S_LIVESTICK
        102, 1, 8, 0, 900, 0, 0, 901, // S_LIVESTICK2
        103, 0, -1, 0, 0, 0, 0, 902, // S_MEAT2
        104, 0, -1, 0, 0, 0, 0, 903, // S_MEAT3
        105, 0, -1, 0, 0, 0, 0, 904, // S_MEAT4
        106, 0, -1, 0, 0, 0, 0, 905, // S_MEAT5
        107, 0, -1, 0, 0, 0, 0, 906, // S_STALAGTITE
        108, 0, -1, 0, 0, 0, 0, 907, // S_TALLGRNCOL
        109, 0, -1, 0, 0, 0, 0, 908, // S_SHRTGRNCOL
        110, 0, -1, 0, 0, 0, 0, 909, // S_TALLREDCOL
        111, 0, -1, 0, 0, 0, 0, 910, // S_SHRTREDCOL
        112, 32768, -1, 0, 0, 0, 0, 911, // S_CANDLESTIK
        113, 32768, -1, 0, 0, 0, 0, 912, // S_CANDELABRA
        114, 0, -1, 0, 0, 0, 0, 913, // S_SKULLCOL
        115, 0, -1, 0, 0, 0, 0, 914, // S_TORCHTREE
        116, 0, -1, 0, 0, 0, 0, 915, // S_BIGTREE
        117, 0, -1, 0, 0, 0, 0, 916, // S_TECHPILLAR
        118, 32768, 6, 0, 918, 0, 0, 917, // S_EVILEYE
        118, 32769, 6, 0, 919, 0, 0, 918, // S_EVILEYE2
        118, 32770, 6, 0, 920, 0, 0, 919, // S_EVILEYE3
        118, 32769, 6, 0, 917, 0, 0, 920, // S_EVILEYE4
        119, 32768, 6, 0, 922, 0, 0, 921, // S_FLOATSKULL
        119, 32769, 6, 0, 923, 0, 0, 922, // S_FLOATSKULL2
        119, 32770, 6, 0, 921, 0, 0, 923, // S_FLOATSKULL3
        120, 0, 14, 0, 925, 0, 0, 924, // S_HEARTCOL
        120, 1, 14, 0, 924, 0, 0, 925, // S_HEARTCOL2
        121, 32768, 4, 0, 927, 0, 0, 926, // S_BLUETORCH
        121, 32769, 4, 0, 928, 0, 0, 927, // S_BLUETORCH2
        121, 32770, 4, 0, 929, 0, 0, 928, // S_BLUETORCH3
        121, 32771, 4, 0, 926, 0, 0, 929, // S_BLUETORCH4
        122, 32768, 4, 0, 931, 0, 0, 930, // S_GREENTORCH
        122, 32769, 4, 0, 932, 0, 0, 931, // S_GREENTORCH2
        122, 32770, 4, 0, 933, 0, 0, 932, // S_GREENTORCH3
        122, 32771, 4, 0, 930, 0, 0, 933, // S_GREENTORCH4
        123, 32768, 4, 0, 935, 0, 0, 934, // S_REDTORCH
        123, 32769, 4, 0, 936, 0, 0, 935, // S_REDTORCH2
        123, 32770, 4, 0, 937, 0, 0, 936, // S_REDTORCH3
        123, 32771, 4, 0, 934, 0, 0, 937, // S_REDTORCH4
        124, 32768, 4, 0, 939, 0, 0, 938, // S_BTORCHSHRT
        124, 32769, 4, 0, 940, 0, 0, 939, // S_BTORCHSHRT2
        124, 32770, 4, 0, 941, 0, 0, 940, // S_BTORCHSHRT3
        124, 32771, 4, 0, 938, 0, 0, 941, // S_BTORCHSHRT4
        125, 32768, 4, 0, 943, 0, 0, 942, // S_GTORCHSHRT
        125, 32769, 4, 0, 944, 0, 0, 943, // S_GTORCHSHRT2
        125, 32770, 4, 0, 945, 0, 0, 944, // S_GTORCHSHRT3
        125, 32771, 4, 0, 942, 0, 0, 945, // S_GTORCHSHRT4
        126, 32768, 4, 0, 947, 0, 0, 946, // S_RTORCHSHRT
        126, 32769, 4, 0, 948, 0, 0, 947, // S_RTORCHSHRT2
        126, 32770, 4, 0, 949, 0, 0, 948, // S_RTORCHSHRT3
        126, 32771, 4, 0, 946, 0, 0, 949, // S_RTORCHSHRT4
        127, 0, -1, 0, 0, 0, 0, 950, // S_HANGNOGUTS
        128, 0, -1, 0, 0, 0, 0, 951, // S_HANGBNOBRAIN
        129, 0, -1, 0, 0, 0, 0, 952, // S_HANGTLOOKDN
        130, 0, -1, 0, 0, 0, 0, 953, // S_HANGTSKULL
        131, 0, -1, 0, 0, 0, 0, 954, // S_HANGTLOOKUP
        132, 0, -1, 0, 0, 0, 0, 955, // S_HANGTNOBRAIN
        133, 0, -1, 0, 0, 0, 0, 956, // S_COLONGIBS
        134, 0, -1, 0, 0, 0, 0, 957, // S_SMALLPOOL
        135, 0, -1, 0, 0, 0, 0, 958, // S_BRAINSTEM
        136, 32768, 4, 0, 960, 0, 0, 959, // S_TECHLAMP
        136, 32769, 4, 0, 961, 0, 0, 960, // S_TECHLAMP2
        136, 32770, 4, 0, 962, 0, 0, 961, // S_TECHLAMP3
        136, 32771, 4, 0, 959, 0, 0, 962, // S_TECHLAMP4
        137, 32768, 4, 0, 964, 0, 0, 963, // S_TECH2LAMP
        137, 32769, 4, 0, 965, 0, 0, 964, // S_TECH2LAMP2
        137, 32770, 4, 0, 966, 0, 0, 965, // S_TECH2LAMP3
        137, 32771, 4, 0, 963, 0, 0, 966]; // S_TECH2LAMP4
    // every kind of thing: number on the map, then the fields of mobjinfo_t
    arnThings : ARRAY[0..3150] OF DINT := [
        -1, 149, 100, 150, 0, 0, 0, 156, 255, 25, 0, 154, 158, 165, 57, 0, 1048576, 3670016, 100, 0, 0, 33557510, 0, // MT_PLAYER
        3004, 174, 20, 176, 36, 8, 1, 187, 200, 27, 0, 184, 189, 194, 59, 8, 1310720, 3670016, 100, 0, 75, 4194310, 203, // MT_POSSESSED
        9, 207, 30, 209, 37, 8, 0, 220, 170, 27, 0, 217, 222, 227, 60, 8, 1310720, 3670016, 100, 0, 75, 4194310, 236, // MT_SHOTGUY
        64, 241, 700, 243, 48, 8, 0, 269, 10, 28, 0, 255, 271, 0, 71, 15, 1310720, 3670016, 500, 0, 80, 4194310, 0, // MT_VILE
        -1, 281, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_FIRE
        66, 321, 300, 323, 106, 8, 0, 343, 100, 27, 335, 339, 345, 0, 74, 10, 1310720, 3670016, 500, 0, 105, 4194310, 351, // MT_UNDEAD
        -1, 316, 1000, 0, 107, 8, 0, 0, 0, 0, 0, 0, 318, 0, 82, 655360, 720896, 524288, 100, 10, 0, 67088, 0, // MT_TRACER
        -1, 311, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_SMOKE
        67, 362, 600, 364, 49, 8, 0, 386, 80, 29, 0, 376, 388, 0, 100, 8, 3145728, 4194304, 1000, 0, 75, 4194310, 398, // MT_FATSO
        -1, 357, 1000, 0, 16, 8, 0, 0, 0, 0, 0, 0, 359, 0, 17, 1310720, 393216, 524288, 100, 8, 0, 67088, 0, // MT_FATSHOT
        65, 406, 70, 408, 37, 8, 0, 420, 170, 27, 0, 416, 422, 429, 60, 8, 1310720, 3670016, 100, 0, 75, 4194310, 435, // MT_CHAINGUY
        3001, 442, 60, 444, 39, 8, 0, 455, 200, 27, 452, 452, 457, 462, 62, 8, 1310720, 3670016, 100, 0, 76, 4194310, 470, // MT_TROOP
        3002, 475, 150, 477, 41, 8, 52, 488, 180, 26, 485, 0, 490, 0, 64, 10, 1966080, 3670016, 400, 0, 77, 4194310, 496, // MT_SERGEANT
        58, 475, 150, 477, 41, 8, 52, 488, 180, 26, 485, 0, 490, 0, 64, 10, 1966080, 3670016, 400, 0, 77, 4456454, 496, // MT_SHADOWS
        3005, 502, 400, 503, 42, 8, 0, 507, 128, 26, 0, 504, 510, 0, 65, 8, 2031616, 3670016, 400, 0, 77, 4211206, 516, // MT_HEAD
        3003, 527, 1000, 529, 43, 8, 0, 540, 50, 26, 537, 537, 542, 0, 67, 8, 1572864, 4194304, 1000, 0, 77, 4194310, 549, // MT_BRUISER
        -1, 522, 1000, 0, 16, 8, 0, 0, 0, 0, 0, 0, 524, 0, 17, 983040, 393216, 524288, 100, 8, 0, 67088, 0, // MT_BRUISERSHOT
        69, 556, 500, 558, 47, 8, 0, 569, 50, 26, 566, 566, 571, 0, 72, 8, 1572864, 4194304, 1000, 0, 77, 4194310, 578, // MT_KNIGHT
        3006, 585, 100, 587, 0, 8, 51, 593, 256, 26, 0, 589, 595, 0, 17, 8, 1048576, 3670016, 50, 3, 77, 16902, 0, // MT_SKULL
        7, 601, 3000, 603, 45, 8, 2, 619, 40, 26, 0, 615, 621, 0, 69, 12, 8388608, 6553600, 1000, 0, 77, 4194310, 0, // MT_SPIDER
        68, 632, 500, 634, 46, 8, 0, 651, 128, 26, 0, 647, 653, 0, 70, 12, 4194304, 4194304, 600, 0, 78, 4194310, 660, // MT_BABY
        16, 674, 4000, 676, 44, 8, 0, 690, 20, 26, 0, 684, 691, 0, 68, 16, 2621440, 7208960, 1000, 0, 77, 4194310, 0, // MT_CYBORG
        71, 701, 400, 702, 50, 8, 0, 712, 128, 30, 0, 708, 714, 0, 73, 8, 2031616, 3670016, 400, 0, 77, 4211206, 720, // MT_PAIN
        84, 726, 50, 728, 101, 8, 0, 742, 170, 27, 0, 736, 744, 749, 102, 8, 1310720, 3670016, 100, 0, 75, 4194310, 758, // MT_WOLFSS
        72, 763, 100, 0, 0, 8, 0, 776, 256, 103, 0, 0, 764, 0, 104, 0, 1048576, 4718592, 10000000, 0, 0, 4195078, 0, // MT_KEEN
        88, 778, 250, 0, 0, 8, 0, 779, 255, 97, 0, 0, 780, 0, 98, 0, 1048576, 1048576, 10000000, 0, 0, 6, 0, // MT_BOSSBRAIN
        89, 784, 1000, 785, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 2097152, 100, 0, 0, 24, 0, // MT_BOSSSPIT
        87, 0, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 2097152, 100, 0, 0, 24, 0, // MT_BOSSTARGET
        -1, 787, 1000, 0, 94, 8, 0, 0, 0, 0, 0, 0, 0, 0, 17, 655360, 393216, 2097152, 100, 3, 0, 71184, 0, // MT_SPAWNSHOT
        -1, 791, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_SPAWNFIRE
        2035, 806, 20, 0, 0, 8, 0, 0, 0, 0, 0, 0, 808, 0, 82, 0, 655360, 2752512, 100, 0, 0, 524294, 0, // MT_BARREL
        -1, 97, 1000, 0, 16, 8, 0, 0, 0, 0, 0, 0, 99, 0, 17, 655360, 393216, 524288, 100, 3, 0, 67088, 0, // MT_TROOPSHOT
        -1, 102, 1000, 0, 16, 8, 0, 0, 0, 0, 0, 0, 104, 0, 17, 655360, 393216, 524288, 100, 5, 0, 67088, 0, // MT_HEADSHOT
        -1, 114, 1000, 0, 14, 8, 0, 0, 0, 0, 0, 0, 127, 0, 82, 1310720, 720896, 524288, 100, 20, 0, 67088, 0, // MT_ROCKET
        -1, 107, 1000, 0, 8, 8, 0, 0, 0, 0, 0, 0, 109, 0, 17, 1638400, 851968, 524288, 100, 5, 0, 67088, 0, // MT_PLASMA
        -1, 115, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 117, 0, 15, 1638400, 851968, 524288, 100, 100, 0, 67088, 0, // MT_BFG
        -1, 667, 1000, 0, 8, 8, 0, 0, 0, 0, 0, 0, 669, 0, 17, 1638400, 851968, 524288, 100, 5, 0, 67088, 0, // MT_ARACHPLAZ
        -1, 93, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_PUFF
        -1, 90, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 16, 0, // MT_BLOOD
        -1, 130, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_TFOG
        -1, 142, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_IFOG
        14, 0, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 24, 0, // MT_TELEPORTMAN
        -1, 123, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 528, 0, // MT_EXTRABFG
        2018, 802, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC0
        2019, 804, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC1
        2014, 816, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MISC2
        2015, 822, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MISC3
        5, 828, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 33554433, 0, // MT_MISC4
        13, 830, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 33554433, 0, // MT_MISC5
        6, 832, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 33554433, 0, // MT_MISC6
        39, 838, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 33554433, 0, // MT_MISC7
        38, 836, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 33554433, 0, // MT_MISC8
        40, 834, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 33554433, 0, // MT_MISC9
        2011, 840, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC10
        2012, 841, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC11
        2013, 842, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MISC12
        2022, 848, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_INV
        2023, 852, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MISC13
        2024, 853, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_INS
        2025, 861, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC14
        2026, 862, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MISC15
        2045, 868, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MISC16
        83, 857, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 8388609, 0, // MT_MEGA
        2007, 870, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_CLIP
        2048, 871, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC17
        2010, 872, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC18
        2046, 873, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC19
        2047, 874, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC20
        17, 875, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC21
        2008, 876, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC22
        2049, 877, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC23
        8, 878, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC24
        2006, 879, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC25
        2002, 880, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_CHAINGUN
        2005, 881, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC26
        2003, 882, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC27
        2004, 883, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_MISC28
        2001, 884, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_SHOTGUN
        82, 885, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 1, 0, // MT_SUPERSHOTGUN
        85, 959, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC29
        86, 963, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC30
        2028, 886, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC31
        30, 907, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC32
        31, 908, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC33
        32, 909, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC34
        33, 910, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC35
        37, 913, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC36
        36, 924, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC37
        41, 917, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC38
        42, 921, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC39
        43, 914, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC40
        44, 926, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC41
        45, 930, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC42
        46, 934, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC43
        55, 938, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC44
        56, 942, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC45
        57, 946, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC46
        47, 906, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC47
        48, 916, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC48
        34, 911, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC49
        35, 912, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC50
        49, 888, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 4456448, 100, 0, 0, 770, 0, // MT_MISC51
        50, 902, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 5505024, 100, 0, 0, 770, 0, // MT_MISC52
        51, 903, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 5505024, 100, 0, 0, 770, 0, // MT_MISC53
        52, 904, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 4456448, 100, 0, 0, 770, 0, // MT_MISC54
        53, 905, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 3407872, 100, 0, 0, 770, 0, // MT_MISC55
        59, 902, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 5505024, 100, 0, 0, 768, 0, // MT_MISC56
        60, 904, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 4456448, 100, 0, 0, 768, 0, // MT_MISC57
        61, 903, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 3407872, 100, 0, 0, 768, 0, // MT_MISC58
        62, 905, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 3407872, 100, 0, 0, 768, 0, // MT_MISC59
        63, 888, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 4456448, 100, 0, 0, 768, 0, // MT_MISC60
        22, 515, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC61
        15, 164, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC62
        18, 193, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC63
        21, 495, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC64
        23, 600, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC65
        20, 461, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC66
        19, 226, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC67
        10, 173, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC68
        12, 173, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC69
        28, 894, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC70
        24, 895, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 0, 0, // MT_MISC71
        27, 896, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC72
        29, 897, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC73
        25, 899, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC74
        26, 900, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC75
        54, 915, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2097152, 1048576, 100, 0, 0, 2, 0, // MT_MISC76
        70, 813, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 1048576, 100, 0, 0, 2, 0, // MT_MISC77
        73, 950, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 5767168, 100, 0, 0, 770, 0, // MT_MISC78
        74, 951, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 5767168, 100, 0, 0, 770, 0, // MT_MISC79
        75, 952, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 4194304, 100, 0, 0, 770, 0, // MT_MISC80
        76, 953, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 4194304, 100, 0, 0, 770, 0, // MT_MISC81
        77, 954, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 4194304, 100, 0, 0, 770, 0, // MT_MISC82
        78, 955, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1048576, 4194304, 100, 0, 0, 770, 0, // MT_MISC83
        79, 956, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 16, 0, // MT_MISC84
        80, 957, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 16, 0, // MT_MISC85
        81, 958, 1000, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1310720, 1048576, 100, 0, 0, 16, 0]; // MT_MISC86
    // every weapon: the fields of weaponinfo_t
    arnWeapons : ARRAY[0..53] OF DINT := [
        5, 4, 3, 2, 5, 0, // fist
        0, 12, 11, 10, 13, 17, // pistol
        1, 20, 19, 18, 21, 30, // shotgun
        0, 51, 50, 49, 52, 55, // chaingun
        3, 59, 58, 57, 60, 63, // rocket launcher
        2, 76, 75, 74, 77, 79, // plasma gun
        2, 83, 82, 81, 84, 88, // BFG
        5, 70, 69, 67, 71, 0, // chainsaw
        1, 34, 33, 32, 35, 47]; // super shotgun
END_VAR
''', None, None),
("gvl", "GVL_DoomText", '''{attribute 'qualified_only'}
// DOOM's texts
VAR_GLOBAL
    arsTitle : ARRAY[0..140] OF STRING(40) := [ // the levels: DOOM, DOOM 2, Plutonia, TNT
        'E1M1: Hangar',
        'E1M2: Nuclear Plant',
        'E1M3: Toxin Refinery',
        'E1M4: Command Control',
        'E1M5: Phobos Lab',
        'E1M6: Central Processing',
        'E1M7: Computer Station',
        'E1M8: Phobos Anomaly',
        'E1M9: Military Base',
        'E2M1: Deimos Anomaly',
        'E2M2: Containment Area',
        'E2M3: Refinery',
        'E2M4: Deimos Lab',
        'E2M5: Command Center',
        'E2M6: Halls of the Damned',
        'E2M7: Spawning Vats',
        'E2M8: Tower of Babel',
        'E2M9: Fortress of Mystery',
        'E3M1: Hell Keep',
        'E3M2: Slough of Despair',
        'E3M3: Pandemonium',
        'E3M4: House of Pain',
        'E3M5: Unholy Cathedral',
        'E3M6: Mt. Erebus',
        'E3M7: Limbo',
        'E3M8: Dis',
        'E3M9: Warrens',
        'E4M1: Hell Beneath',
        'E4M2: Perfect Hatred',
        'E4M3: Sever The Wicked',
        'E4M4: Unruly Evil',
        'E4M5: They Will Repent',
        'E4M6: Against Thee Wickedly',
        'E4M7: And Hell Followed',
        'E4M8: Unto The Cruel',
        'E4M9: Fear',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'NEWLEVEL',
        'level 1: entryway',
        'level 2: underhalls',
        'level 3: the gantlet',
        'level 4: the focus',
        'level 5: the waste tunnels',
        'level 6: the crusher',
        'level 7: dead simple',
        'level 8: tricks and traps',
        'level 9: the pit',
        'level 10: refueling base',
        'level 11: $'o$' of destruction!',
        'level 12: the factory',
        'level 13: downtown',
        'level 14: the inmost dens',
        'level 15: industrial zone',
        'level 16: suburbs',
        'level 17: tenements',
        'level 18: the courtyard',
        'level 19: the citadel',
        'level 20: gotcha!',
        'level 21: nirvana',
        'level 22: the catacombs',
        'level 23: barrels o$' fun',
        'level 24: the chasm',
        'level 25: bloodfalls',
        'level 26: the abandoned mines',
        'level 27: monster condo',
        'level 28: the spirit world',
        'level 29: the living end',
        'level 30: icon of sin',
        'level 31: wolfenstein',
        'level 32: grosse',
        'level 1: congo',
        'level 2: well of souls',
        'level 3: aztec',
        'level 4: caged',
        'level 5: ghost town',
        'level 6: baron$'s lair',
        'level 7: caughtyard',
        'level 8: realm',
        'level 9: abattoire',
        'level 10: onslaught',
        'level 11: hunted',
        'level 12: speed',
        'level 13: the crypt',
        'level 14: genesis',
        'level 15: the twilight',
        'level 16: the omen',
        'level 17: compound',
        'level 18: neurosphere',
        'level 19: nme',
        'level 20: the death domain',
        'level 21: slayer',
        'level 22: impossible mission',
        'level 23: tombstone',
        'level 24: the final frontier',
        'level 25: the temple of darkness',
        'level 26: bunker',
        'level 27: anti-christ',
        'level 28: the sewers',
        'level 29: odyssey of noises',
        'level 30: the gateway of hell',
        'level 31: cyberden',
        'level 32: go 2 it',
        'level 1: system control',
        'level 2: human bbq',
        'level 3: power control',
        'level 4: wormhole',
        'level 5: hanger',
        'level 6: open season',
        'level 7: prison',
        'level 8: metal',
        'level 9: stronghold',
        'level 10: redemption',
        'level 11: storage facility',
        'level 12: crater',
        'level 13: nukage processing',
        'level 14: steel works',
        'level 15: dead zone',
        'level 16: deepest reaches',
        'level 17: processing area',
        'level 18: mill',
        'level 19: shipping/respawning',
        'level 20: central processing',
        'level 21: administration center',
        'level 22: habitat',
        'level 23: lunar mining project',
        'level 24: quarry',
        'level 25: baron$'s den',
        'level 26: ballistyx',
        'level 27: mount pain',
        'level 28: heck',
        'level 29: river styx',
        'level 30: last call',
        'level 31: pharaoh',
        'level 32: caribbean'];
    arsEndFlat : ARRAY[0..21] OF STRING(8) := [ // the background of the stories
        'FLOOR4_8', 'SFLR6_1', 'MFLR8_4', 'MFLR8_3', 'SLIME16', 'RROCK14', 'RROCK07', 'RROCK17',
        'RROCK13', 'RROCK19', 'SLIME16', 'RROCK14', 'RROCK07', 'RROCK17', 'RROCK13', 'RROCK19',
        'SLIME16', 'RROCK14', 'RROCK07', 'RROCK17', 'RROCK13', 'RROCK19'];
    arnStory : ARRAY[0..22] OF DINT := [0, 16, 33, 50, 66, 78, 95, 104, 120, 125, 129, 141, 150, 158, 169, 174, 184, 196, 202, 212, 224, 228, 231]; // the first line of each story
    arsStory : ARRAY[0..230] OF STRING(80) := [ // the stories
        'Once you beat the big badasses and',
        'clean out the moon base you$'re supposed',
        'to win, aren$'t you? Aren$'t you? Where$'s',
        'your fat reward and ticket home? What',
        'the hell is this? It$'s not supposed to',
        'end this way!',
        '',
        'It stinks like rotten meat, but looks',
        'like the lost Deimos base.  Looks like',
        'you$'re stuck on The Shores of Hell.',
        'The only way out is through.',
        '',
        'To continue the DOOM experience, play',
        'The Shores of Hell and its amazing',
        'sequel, Inferno!',
        '',
        'You$'ve done it! The hideous cyber-',
        'demon lord that ruled the lost Deimos',
        'moon base has been slain and you',
        'are triumphant! But ... where are',
        'you? You clamber to the edge of the',
        'moon and look down to see the awful',
        'truth.',
        '',
        'Deimos floats above Hell itself!',
        'You$'ve never heard of anyone escaping',
        'from Hell, but you$'ll make the bastards',
        'sorry they ever heard of you! Quickly,',
        'you rappel down to  the surface of',
        'Hell.',
        '',
        'Now, it$'s on to the final chapter of',
        'DOOM! -- Inferno.',
        'The loathsome spiderdemon that',
        'masterminded the invasion of the moon',
        'bases and caused so much death has had',
        'its ass kicked for all time.',
        '',
        'A hidden doorway opens and you enter.',
        'You$'ve proven too tough for Hell to',
        'contain, and now Hell at last plays',
        'fair -- for you emerge from the door',
        'to see the green fields of Earth!',
        'Home at last.',
        '',
        'You wonder what$'s been happening on',
        'Earth while you were battling evil',
        'unleashed. It$'s good that no Hell-',
        'spawn could have come through that',
        'door with you ...',
        'the spider mastermind must have sent forth',
        'its legions of hellspawn before your',
        'final confrontation with that terrible',
        'beast from hell.  but you stepped forward',
        'and brought forth eternal damnation and',
        'suffering upon the horde as a true hero',
        'would in the face of something so evil.',
        '',
        'besides, someone was gonna pay for what',
        'happened to daisy, your pet rabbit.',
        '',
        'but now, you see spread before you more',
        'potential pain and gibbitude as a nation',
        'of demons run amok among our cities.',
        '',
        'next stop, hell on earth!',
        'YOU HAVE ENTERED DEEPLY INTO THE INFESTED',
        'STARPORT. BUT SOMETHING IS WRONG. THE',
        'MONSTERS HAVE BROUGHT THEIR OWN REALITY',
        'WITH THEM, AND THE STARPORT$'S TECHNOLOGY',
        'IS BEING SUBVERTED BY THEIR PRESENCE.',
        '',
        'AHEAD, YOU SEE AN OUTPOST OF HELL, A',
        'FORTIFIED ZONE. IF YOU CAN GET PAST IT,',
        'YOU CAN PENETRATE INTO THE HAUNTED HEART',
        'OF THE STARBASE AND FIND THE CONTROLLING',
        'SWITCH WHICH HOLDS EARTH$'S POPULATION',
        'HOSTAGE.',
        'YOU HAVE WON! YOUR VICTORY HAS ENABLED',
        'HUMANKIND TO EVACUATE EARTH AND ESCAPE',
        'THE NIGHTMARE.  NOW YOU ARE THE ONLY',
        'HUMAN LEFT ON THE FACE OF THE PLANET.',
        'CANNIBAL MUTATIONS, CARNIVOROUS ALIENS,',
        'AND EVIL SPIRITS ARE YOUR ONLY NEIGHBORS.',
        'YOU SIT BACK AND WAIT FOR DEATH, CONTENT',
        'THAT YOU HAVE SAVED YOUR SPECIES.',
        '',
        'BUT THEN, EARTH CONTROL BEAMS DOWN A',
        'MESSAGE FROM SPACE: "SENSORS HAVE LOCATED',
        'THE SOURCE OF THE ALIEN INVASION. IF YOU',
        'GO THERE, YOU MAY BE ABLE TO BLOCK THEIR',
        'ENTRY.  THE ALIEN BASE IS IN THE HEART OF',
        'YOUR OWN HOME CITY, NOT FAR FROM THE',
        'STARPORT." SLOWLY AND PAINFULLY YOU GET',
        'UP AND RETURN TO THE FRAY.',
        'YOU ARE AT THE CORRUPT HEART OF THE CITY,',
        'SURROUNDED BY THE CORPSES OF YOUR ENEMIES.',
        'YOU SEE NO WAY TO DESTROY THE CREATURES$'',
        'ENTRYWAY ON THIS SIDE, SO YOU CLENCH YOUR',
        'TEETH AND PLUNGE THROUGH IT.',
        '',
        'THERE MUST BE A WAY TO CLOSE IT ON THE',
        'OTHER SIDE. WHAT DO YOU CARE IF YOU$'VE',
        'GOT TO GO THROUGH HELL TO GET TO IT?',
        'THE HORRENDOUS VISAGE OF THE BIGGEST',
        'DEMON YOU$'VE EVER SEEN CRUMBLES BEFORE',
        'YOU, AFTER YOU PUMP YOUR ROCKETS INTO',
        'HIS EXPOSED BRAIN. THE MONSTER SHRIVELS',
        'UP AND DIES, ITS THRASHING LIMBS',
        'DEVASTATING UNTOLD MILES OF HELL$'S',
        'SURFACE.',
        '',
        'YOU$'VE DONE IT. THE INVASION IS OVER.',
        'EARTH IS SAVED. HELL IS A WRECK. YOU',
        'WONDER WHERE BAD FOLKS WILL GO WHEN THEY',
        'DIE, NOW. WIPING THE SWEAT FROM YOUR',
        'FOREHEAD YOU BEGIN THE LONG TREK BACK',
        'HOME. REBUILDING EARTH OUGHT TO BE A',
        'LOT MORE FUN THAN RUINING IT WAS.',
        '',
        'CONGRATULATIONS, YOU$'VE FOUND THE SECRET',
        'LEVEL! LOOKS LIKE IT$'S BEEN BUILT BY',
        'HUMANS, RATHER THAN DEMONS. YOU WONDER',
        'WHO THE INMATES OF THIS CORNER OF HELL',
        'WILL BE.',
        'CONGRATULATIONS, YOU$'VE FOUND THE',
        'SUPER SECRET LEVEL!  YOU$'D BETTER',
        'BLAZE THROUGH THIS ONE!',
        '',
        'You$'ve fought your way out of the infested',
        'experimental labs.   It seems that UAC has',
        'once again gulped it down.  With their',
        'high turnover, it must be hard for poor',
        'old UAC to buy corporate health insurance',
        'nowadays..',
        '',
        'Ahead lies the military complex, now',
        'swarming with diseased horrors hot to get',
        'their teeth into you. With luck, the',
        'complex still has some warlike ordnance',
        'laying around.',
        'You hear the grinding of heavy machinery',
        'ahead.  You sure hope they$'re not stamping',
        'out new hellspawn, but you$'re ready to',
        'ream out a whole herd if you have to.',
        'They might be planning a blood feast, but',
        'you feel about as mean as two thousand',
        'maniacs packed into one mad killer.',
        '',
        'You don$'t plan to go down easy.',
        'The vista opening ahead looks real damn',
        'familiar. Smells familiar, too -- like',
        'fried excrement. You didn$'t like this',
        'place before, and you sure as hell ain$'t',
        'planning to like it now. The more you',
        'brood on it, the madder you get.',
        'Hefting your gun, an evil grin trickles',
        'onto your face. Time to take some names.',
        'Suddenly, all is silent, from one horizon',
        'to the other. The agonizing echo of Hell',
        'fades away, the nightmare sky turns to',
        'blue, the heaps of monster corpses start ',
        'to evaporate along with the evil stench ',
        'that filled the air. Jeeze, maybe you$'ve',
        'done it. Have you really won?',
        '',
        'Something rumbles in the distance.',
        'A blue light begins to glow inside the',
        'ruined skull of the demon-spitter.',
        'What now? Looks totally different. Kind',
        'of like King Tut$'s condo. Well,',
        'whatever$'s here can$'t be any worse',
        'than usual. Can it?  Or maybe it$'s best',
        'to let sleeping gods lie..',
        'Time for a vacation. You$'ve burst the',
        'bowels of hell and by golly you$'re ready',
        'for a break. You mutter to yourself,',
        'Maybe someone else can kick Hell$'s ass',
        'next time around. Ahead lies a quiet town,',
        'with peaceful flowing water, quaint',
        'buildings, and presumably no Hellspawn.',
        '',
        'As you step off the transport, you hear',
        'the stomp of a cyberdemon$'s iron shoe.',
        'You gloat over the steaming carcass of the',
        'Guardian.  With its death, you$'ve wrested',
        'the Accelerator from the stinking claws',
        'of Hell.  You relax and glance around the',
        'room.  Damn!  There was supposed to be at',
        'least one working prototype, but you can$'t',
        'see it. The demons must have taken it.',
        '',
        'You must find the prototype, or all your',
        'struggles will have been wasted. Keep',
        'moving, keep fighting, keep killing.',
        'Oh yes, keep living, too.',
        'Even the deadly Arch-Vile labyrinth could',
        'not stop you, and you$'ve gotten to the',
        'prototype Accelerator which is soon',
        'efficiently and permanently deactivated.',
        '',
        'You$'re good at that kind of thing.',
        'You$'ve bashed and battered your way into',
        'the heart of the devil-hive.  Time for a',
        'Search-and-Destroy mission, aimed at the',
        'Gatekeeper, whose foul offspring is',
        'cascading to Earth.  Yeah, he$'s bad. But',
        'you know who$'s worse!',
        '',
        'Grinning evilly, you check your gear, and',
        'get ready to give the bastard a little Hell',
        'of your own making!',
        'The Gatekeeper$'s evil face is splattered',
        'all over the place.  As its tattered corpse',
        'collapses, an inverted Gate forms and',
        'sucks down the shards of the last',
        'prototype Accelerator, not to mention the',
        'few remaining demons.  You$'re done. Hell',
        'has gone back to pounding bad dead folks ',
        'instead of good live ones.  Remember to',
        'tell your grandkids to put a rocket',
        'launcher in your coffin. If you go to Hell',
        'when you die, you$'ll need it for some',
        'final cleaning-up ...',
        'You$'ve found the second-hardest level we',
        'got. Hope you have a saved game a level or',
        'two previous.  If not, be prepared to die',
        'aplenty. For master marines only.',
        'Betcha wondered just what WAS the hardest',
        'level we had ready for ya?  Now you know.',
        'No one gets out alive.'];
    arsCast : ARRAY[0..16] OF STRING(24) := [ // the monsters at the end of DOOM 2
        'ZOMBIEMAN', 'SHOTGUN GUY', 'HEAVY WEAPON DUDE', 'IMP',
        'DEMON', 'LOST SOUL', 'CACODEMON', 'HELL KNIGHT',
        'BARON OF HELL', 'ARACHNOTRON', 'PAIN ELEMENTAL', 'REVENANT',
        'MANCUBUS', 'ARCH-VILE', 'THE SPIDER MASTERMIND', 'THE CYBERDEMON',
        'OUR HERO'];
    arsSprite : ARRAY[0..137] OF STRING(4) := [ // the names of the sprites
        'TROO', 'SHTG', 'PUNG', 'PISG', 'PISF', 'SHTF', 'SHT2', 'CHGG', 'CHGF', 'MISG',
        'MISF', 'SAWG', 'PLSG', 'PLSF', 'BFGG', 'BFGF', 'BLUD', 'PUFF', 'BAL1', 'BAL2',
        'PLSS', 'PLSE', 'MISL', 'BFS1', 'BFE1', 'BFE2', 'TFOG', 'IFOG', 'PLAY', 'POSS',
        'SPOS', 'VILE', 'FIRE', 'FATB', 'FBXP', 'SKEL', 'MANF', 'FATT', 'CPOS', 'SARG',
        'HEAD', 'BAL7', 'BOSS', 'BOS2', 'SKUL', 'SPID', 'BSPI', 'APLS', 'APBX', 'CYBR',
        'PAIN', 'SSWV', 'KEEN', 'BBRN', 'BOSF', 'ARM1', 'ARM2', 'BAR1', 'BEXP', 'FCAN',
        'BON1', 'BON2', 'BKEY', 'RKEY', 'YKEY', 'BSKU', 'RSKU', 'YSKU', 'STIM', 'MEDI',
        'SOUL', 'PINV', 'PSTR', 'PINS', 'MEGA', 'SUIT', 'PMAP', 'PVIS', 'CLIP', 'AMMO',
        'ROCK', 'BROK', 'CELL', 'CELP', 'SHEL', 'SBOX', 'BPAK', 'BFUG', 'MGUN', 'CSAW',
        'LAUN', 'PLAS', 'SHOT', 'SGN2', 'COLU', 'SMT2', 'GOR1', 'POL2', 'POL5', 'POL4',
        'POL3', 'POL1', 'POL6', 'GOR2', 'GOR3', 'GOR4', 'GOR5', 'SMIT', 'COL1', 'COL2',
        'COL3', 'COL4', 'CAND', 'CBRA', 'COL6', 'TRE1', 'TRE2', 'ELEC', 'CEYE', 'FSKU',
        'COL5', 'TBLU', 'TGRN', 'TRED', 'SMBT', 'SMGT', 'SMRT', 'HDB1', 'HDB2', 'HDB3',
        'HDB4', 'HDB5', 'HDB6', 'POB1', 'POB2', 'BRS1', 'TLMP', 'TLP2'];
    arsSound : ARRAY[0..108] OF STRING(8) := [ // the names of the sounds
        '', 'DSPISTOL', 'DSSHOTGN', 'DSSGCOCK', 'DSDSHTGN', 'DSDBOPN', 'DSDBCLS', 'DSDBLOAD',
        'DSPLASMA', 'DSBFG', 'DSSAWUP', 'DSSAWIDL', 'DSSAWFUL', 'DSSAWHIT', 'DSRLAUNC', 'DSRXPLOD',
        'DSFIRSHT', 'DSFIRXPL', 'DSPSTART', 'DSPSTOP', 'DSDOROPN', 'DSDORCLS', 'DSSTNMOV', 'DSSWTCHN',
        'DSSWTCHX', 'DSPLPAIN', 'DSDMPAIN', 'DSPOPAIN', 'DSVIPAIN', 'DSMNPAIN', 'DSPEPAIN', 'DSSLOP',
        'DSITEMUP', 'DSWPNUP', 'DSOOF', 'DSTELEPT', 'DSPOSIT1', 'DSPOSIT2', 'DSPOSIT3', 'DSBGSIT1',
        'DSBGSIT2', 'DSSGTSIT', 'DSCACSIT', 'DSBRSSIT', 'DSCYBSIT', 'DSSPISIT', 'DSBSPSIT', 'DSKNTSIT',
        'DSVILSIT', 'DSMANSIT', 'DSPESIT', 'DSSKLATK', 'DSSGTATK', 'DSSKEPCH', 'DSVILATK', 'DSCLAW',
        'DSSKESWG', 'DSPLDETH', 'DSPDIEHI', 'DSPODTH1', 'DSPODTH2', 'DSPODTH3', 'DSBGDTH1', 'DSBGDTH2',
        'DSSGTDTH', 'DSCACDTH', 'DSSKLDTH', 'DSBRSDTH', 'DSCYBDTH', 'DSSPIDTH', 'DSBSPDTH', 'DSVILDTH',
        'DSKNTDTH', 'DSPEDTH', 'DSSKEDTH', 'DSPOSACT', 'DSBGACT', 'DSDMACT', 'DSBSPACT', 'DSBSPWLK',
        'DSVILACT', 'DSNOWAY', 'DSBAREXP', 'DSPUNCH', 'DSHOOF', 'DSMETAL', 'DSCHGUN', 'DSTINK',
        'DSBDOPN', 'DSBDCLS', 'DSITMBK', 'DSFLAME', 'DSFLAMST', 'DSGETPOW', 'DSBOSPIT', 'DSBOSCUB',
        'DSBOSSIT', 'DSBOSPN', 'DSBOSDTH', 'DSMANATK', 'DSMANDTH', 'DSSSSIT', 'DSSSDTH', 'DSKEENPN',
        'DSKEENDT', 'DSSKEACT', 'DSSKESIT', 'DSSKEATK', 'DSRADIO'];
    arsMusic : ARRAY[0..67] OF STRING(8) := [ // the names of the songs
        '', 'D_E1M1', 'D_E1M2', 'D_E1M3', 'D_E1M4', 'D_E1M5', 'D_E1M6', 'D_E1M7',
        'D_E1M8', 'D_E1M9', 'D_E2M1', 'D_E2M2', 'D_E2M3', 'D_E2M4', 'D_E2M5', 'D_E2M6',
        'D_E2M7', 'D_E2M8', 'D_E2M9', 'D_E3M1', 'D_E3M2', 'D_E3M3', 'D_E3M4', 'D_E3M5',
        'D_E3M6', 'D_E3M7', 'D_E3M8', 'D_E3M9', 'D_INTER', 'D_INTRO', 'D_BUNNY', 'D_VICTOR',
        'D_INTROA', 'D_RUNNIN', 'D_STALKS', 'D_COUNTD', 'D_BETWEE', 'D_DOOM', 'D_THE_DA', 'D_SHAWN',
        'D_DDTBLU', 'D_IN_CIT', 'D_DEAD', 'D_STLKS2', 'D_THEDA2', 'D_DOOM2', 'D_DDTBL2', 'D_RUNNI2',
        'D_DEAD2', 'D_STLKS3', 'D_ROMERO', 'D_SHAWN2', 'D_MESSAG', 'D_COUNT2', 'D_DDTBL3', 'D_AMPIE',
        'D_THEDA3', 'D_ADRIAN', 'D_MESSG2', 'D_ROMER2', 'D_TENSE', 'D_SHAWN3', 'D_OPENIN', 'D_EVIL',
        'D_ULTIMA', 'D_READ_M', 'D_DM2TTL', 'D_DM2INT'];
    arsWadName : ARRAY[0..4] OF STRING(12) := ['', 'tnt.wad', 'plutonia.wad', 'chex.wad', 'hacx.wad'];
END_VAR
''', None, None),
("fun", "DoomAngle", '''// The direction of a line that goes nDx to the right and nDy up
FUNCTION DoomAngle : DWORD
VAR_INPUT
    pArcTan : POINTER TO DWORD;
    nDx : DINT;
    nDy : DINT;
END_VAR
VAR
    xLeft : BOOL;
    xDown : BOOL;
    xSteep : BOOL;
    dwSmall : DWORD;
    dwBig : DWORD;
    dwAngle : DWORD;
END_VAR
''', '''IF (nDx = 0) AND (nDy = 0) THEN
    DoomAngle := 0;
    RETURN;
END_IF
xLeft := nDx < 0;
xDown := nDy < 0;
IF xLeft THEN
    nDx := -nDx;
END_IF
IF xDown THEN
    nDy := -nDy;
END_IF
xSteep := nDx <= nDy;
IF xSteep THEN
    dwSmall := DINT_TO_DWORD(nDx);
    dwBig := DINT_TO_DWORD(nDy);
ELSE
    dwSmall := DINT_TO_DWORD(nDy);
    dwBig := DINT_TO_DWORD(nDx);
END_IF

// Small divided by big: 2048 = equal
IF dwBig < 512 THEN
    dwSmall := 2048;
ELSE
    dwSmall := dwSmall * 8;
    dwBig := SHR(dwBig, 8);
    dwSmall := dwSmall / dwBig;
    IF dwSmall > 2048 THEN
        dwSmall := 2048;
    END_IF
END_IF
dwAngle := pArcTan[DWORD_TO_DINT(dwSmall)];

IF NOT xLeft THEN
    IF NOT xDown THEN
        IF xSteep THEN
            dwAngle := 16#3FFFFFFF - dwAngle;
        END_IF
    ELSIF xSteep THEN
        dwAngle := 16#C0000000 + dwAngle;
    ELSE
        dwAngle := 0 - dwAngle;
    END_IF
ELSIF NOT xDown THEN
    IF xSteep THEN
        dwAngle := 16#40000000 + dwAngle;
    ELSE
        dwAngle := 16#7FFFFFFF - dwAngle;
    END_IF
ELSIF xSteep THEN
    dwAngle := 16#BFFFFFFF - dwAngle;
ELSE
    dwAngle := 16#80000000 + dwAngle;
END_IF
DoomAngle := dwAngle;
''', "DWORD"),
("fun", "DoomDiv", '''// Divide two numbers with 16 binary places
FUNCTION DoomDiv : DINT
VAR_INPUT
    nA : DINT;
    nB : DINT;
END_VAR
VAR
    liA : LINT;
    liB : LINT;
END_VAR
''', '''liA := DINT_TO_LINT(nA);
liB := DINT_TO_LINT(nB);
IF ABS(liA) / 16384 >= ABS(liB) THEN
    IF (nA < 0) <> (nB < 0) THEN
        DoomDiv := -2147483647;
    ELSE
        DoomDiv := 2147483647;
    END_IF
ELSE
    liA := liA * 65536;
    DoomDiv := LINT_TO_DINT(liA / liB);
END_IF
''', "DINT"),
("fun", "DoomLump", '''// Find a lump (a named piece of the WAD) by name, the last one wins. -1 = not there
FUNCTION DoomLump : DINT
VAR_INPUT
    pLink : POINTER TO ST_DoomLink;
    pName : POINTER TO BYTE; // up to 8 capital letters, ends with 0 when shorter
END_VAR
VAR
    pEntry : POINTER TO BYTE;
    n : DINT;
    j : DINT;
END_VAR
''', '''DoomLump := -1;
FOR n := pLink^.nLumps - 1 TO 0 BY -1 DO
    pEntry := ADR(pLink^.pWad[pLink^.nLumpTable + n * 16 + 8]);
    j := 0;
    WHILE j < 8 DO
        IF pEntry[j] <> pName[j] THEN
            EXIT;
        END_IF
        IF pName[j] = 0 THEN
            j := 7;
        END_IF
        j := j + 1;
    END_WHILE
    IF j = 8 THEN
        DoomLump := n;
        RETURN;
    END_IF
END_FOR
''', "DINT"),
("fun", "DoomMul", '''// Multiply two numbers with 16 binary places
FUNCTION DoomMul : DINT
VAR_INPUT
    nA : DINT;
    nB : DINT;
END_VAR
VAR
    liProduct : LINT;
END_VAR
''', '''liProduct := DINT_TO_LINT(nA) * DINT_TO_LINT(nB);
DoomMul := LWORD_TO_DINT(SHR(LINT_TO_LWORD(liProduct), 16));
''', "DINT"),
("fun", "DoomRandom", '''// The next number from DOOM's table of random numbers, 0..255
FUNCTION DoomRandom : DINT
VAR_INPUT
    pLink : POINTER TO ST_DoomLink;
END_VAR
''', '''pLink^.nRandom := (pLink^.nRandom + 1) MOD 256;
DoomRandom := BYTE_TO_DINT(pLink^.pRandom[pLink^.nRandom]);
''', "DINT"),
("fun", "DoomSay", '''// Show a message at the top of the screen
FUNCTION DoomSay : DINT
VAR_INPUT
    pLink : POINTER TO ST_DoomLink;
    sText : STRING(80);
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO 80 DO
    pLink^.arText[i] := sText[i];
    IF sText[i] = 0 THEN
        EXIT;
    END_IF
END_FOR
pLink^.nMessage := 2;
DoomSay := i;
''', "DINT"),
("fun", "DoomShr", '''// Divide by 2, 4, 8 and so on, always rounded down, also below zero
FUNCTION DoomShr : DINT
VAR_INPUT
    nValue : DINT;
    nBits : DINT;
END_VAR
VAR
    dwValue : DWORD;
    dwZero : DWORD;
END_VAR
''', '''dwZero := 16#80000000;
dwValue := DINT_TO_DWORD(nValue);
dwValue := dwValue XOR dwZero;
DoomShr := DWORD_TO_DINT(SHR(dwValue, nBits)) - DWORD_TO_DINT(SHR(dwZero, nBits));
''', "DINT"),
("fb", "FB_DoomActions", '''// Calls a function by its number: the actions of monsters and weapons, and
// everything else that DOOM does through a pointer to a function
FUNCTION_BLOCK FB_DoomActions
''', '''
''', None),
("method", "Run", '''// ---- a monster or shot shows its next picture
METHOD Run
VAR_INPUT
    nFunction : DINT;
    thing : POINTER TO mobj_t;
END_VAR
''', '''CASE nFunction OF
    23: // A_BFGSpray
        GVL_Doom.fbWeapons.A_BFGSpray(thing);
    24: // A_Explode
        GVL_Doom.fbEnemies.A_Explode(thing);
    25: // A_Pain
        GVL_Doom.fbEnemies.A_Pain(thing);
    26: // A_PlayerScream
        GVL_Doom.fbEnemies.A_PlayerScream(thing);
    27: // A_Fall
        GVL_Doom.fbEnemies.A_Fall(thing);
    28: // A_XScream
        GVL_Doom.fbEnemies.A_XScream(thing);
    29: // A_Look
        GVL_Doom.fbEnemies.A_Look(thing);
    30: // A_Chase
        GVL_Doom.fbEnemies.A_Chase(thing);
    31: // A_FaceTarget
        GVL_Doom.fbEnemies.A_FaceTarget(thing);
    32: // A_PosAttack
        GVL_Doom.fbEnemies.A_PosAttack(thing);
    33: // A_Scream
        GVL_Doom.fbEnemies.A_Scream(thing);
    34: // A_SPosAttack
        GVL_Doom.fbEnemies.A_SPosAttack(thing);
    35: // A_VileChase
        GVL_Doom.fbEnemies.A_VileChase(thing);
    36: // A_VileStart
        GVL_Doom.fbEnemies.A_VileStart(thing);
    37: // A_VileTarget
        GVL_Doom.fbEnemies.A_VileTarget(thing);
    38: // A_VileAttack
        GVL_Doom.fbEnemies.A_VileAttack(thing);
    39: // A_StartFire
        GVL_Doom.fbEnemies.A_StartFire(thing);
    40: // A_Fire
        GVL_Doom.fbEnemies.A_Fire(thing);
    41: // A_FireCrackle
        GVL_Doom.fbEnemies.A_FireCrackle(thing);
    42: // A_Tracer
        GVL_Doom.fbEnemies.A_Tracer(thing);
    43: // A_SkelWhoosh
        GVL_Doom.fbEnemies.A_SkelWhoosh(thing);
    44: // A_SkelFist
        GVL_Doom.fbEnemies.A_SkelFist(thing);
    45: // A_SkelMissile
        GVL_Doom.fbEnemies.A_SkelMissile(thing);
    46: // A_FatRaise
        GVL_Doom.fbEnemies.A_FatRaise(thing);
    47: // A_FatAttack1
        GVL_Doom.fbEnemies.A_FatAttack1(thing);
    48: // A_FatAttack2
        GVL_Doom.fbEnemies.A_FatAttack2(thing);
    49: // A_FatAttack3
        GVL_Doom.fbEnemies.A_FatAttack3(thing);
    50: // A_BossDeath
        GVL_Doom.fbEnemies.A_BossDeath(thing);
    51: // A_CPosAttack
        GVL_Doom.fbEnemies.A_CPosAttack(thing);
    52: // A_CPosRefire
        GVL_Doom.fbEnemies.A_CPosRefire(thing);
    53: // A_TroopAttack
        GVL_Doom.fbEnemies.A_TroopAttack(thing);
    54: // A_SargAttack
        GVL_Doom.fbEnemies.A_SargAttack(thing);
    55: // A_HeadAttack
        GVL_Doom.fbEnemies.A_HeadAttack(thing);
    56: // A_BruisAttack
        GVL_Doom.fbEnemies.A_BruisAttack(thing);
    57: // A_SkullAttack
        GVL_Doom.fbEnemies.A_SkullAttack(thing);
    58: // A_Metal
        GVL_Doom.fbEnemies.A_Metal(thing);
    59: // A_SpidRefire
        GVL_Doom.fbEnemies.A_SpidRefire(thing);
    60: // A_BabyMetal
        GVL_Doom.fbEnemies.A_BabyMetal(thing);
    61: // A_BspiAttack
        GVL_Doom.fbEnemies.A_BspiAttack(thing);
    62: // A_Hoof
        GVL_Doom.fbEnemies.A_Hoof(thing);
    63: // A_CyberAttack
        GVL_Doom.fbEnemies.A_CyberAttack(thing);
    64: // A_PainAttack
        GVL_Doom.fbEnemies.A_PainAttack(thing);
    65: // A_PainDie
        GVL_Doom.fbEnemies.A_PainDie(thing);
    66: // A_KeenDie
        GVL_Doom.fbEnemies.A_KeenDie(thing);
    67: // A_BrainPain
        GVL_Doom.fbEnemies.A_BrainPain(thing);
    68: // A_BrainScream
        GVL_Doom.fbEnemies.A_BrainScream(thing);
    69: // A_BrainDie
        GVL_Doom.fbEnemies.A_BrainDie(thing);
    70: // A_BrainAwake
        GVL_Doom.fbEnemies.A_BrainAwake(thing);
    71: // A_BrainSpit
        GVL_Doom.fbEnemies.A_BrainSpit(thing);
    72: // A_SpawnSound
        GVL_Doom.fbEnemies.A_SpawnSound(thing);
    73: // A_SpawnFly
        GVL_Doom.fbEnemies.A_SpawnFly(thing);
    74: // A_BrainExplode
        GVL_Doom.fbEnemies.A_BrainExplode(thing);
END_CASE
''', None),
("method", "RunWeapon", '''// ---- a weapon shows its next picture
METHOD RunWeapon
VAR_INPUT
    nFunction : DINT;
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''CASE nFunction OF
    1: // A_Light0
        GVL_Doom.fbWeapons.A_Light0(player, psp);
    2: // A_WeaponReady
        GVL_Doom.fbWeapons.A_WeaponReady(player, psp);
    3: // A_Lower
        GVL_Doom.fbWeapons.A_Lower(player, psp);
    4: // A_Raise
        GVL_Doom.fbWeapons.A_Raise(player, psp);
    5: // A_Punch
        GVL_Doom.fbWeapons.A_Punch(player, psp);
    6: // A_ReFire
        GVL_Doom.fbWeapons.A_ReFire(player, psp);
    7: // A_FirePistol
        GVL_Doom.fbWeapons.A_FirePistol(player, psp);
    8: // A_Light1
        GVL_Doom.fbWeapons.A_Light1(player, psp);
    9: // A_FireShotgun
        GVL_Doom.fbWeapons.A_FireShotgun(player, psp);
    10: // A_Light2
        GVL_Doom.fbWeapons.A_Light2(player, psp);
    11: // A_FireShotgun2
        GVL_Doom.fbWeapons.A_FireShotgun2(player, psp);
    12: // A_CheckReload
        GVL_Doom.fbWeapons.A_CheckReload(player, psp);
    13: // A_OpenShotgun2
        GVL_Doom.fbEnemies.A_OpenShotgun2(player, psp);
    14: // A_LoadShotgun2
        GVL_Doom.fbEnemies.A_LoadShotgun2(player, psp);
    15: // A_CloseShotgun2
        GVL_Doom.fbEnemies.A_CloseShotgun2(player, psp);
    16: // A_FireCGun
        GVL_Doom.fbWeapons.A_FireCGun(player, psp);
    17: // A_GunFlash
        GVL_Doom.fbWeapons.A_GunFlash(player, psp);
    18: // A_FireMissile
        GVL_Doom.fbWeapons.A_FireMissile(player, psp);
    19: // A_Saw
        GVL_Doom.fbWeapons.A_Saw(player, psp);
    20: // A_FirePlasma
        GVL_Doom.fbWeapons.A_FirePlasma(player, psp);
    21: // A_BFGsound
        GVL_Doom.fbWeapons.A_BFGsound(player, psp);
    22: // A_FireBFG
        GVL_Doom.fbWeapons.A_FireBFG(player, psp);
END_CASE
''', None),
("method", "Think", '''// ---- everything that moves, once per step
METHOD Think
VAR_INPUT
    nFunction : DINT;
    thinker : POINTER TO thinker_t;
END_VAR
''', '''CASE nFunction OF
    87: // P_MobjThinker
        GVL_Doom.fbThings.P_MobjThinker(ADR(thinker^));
    88: // T_FireFlicker
        GVL_Doom.fbLights.T_FireFlicker(ADR(thinker^));
    89: // T_Glow
        GVL_Doom.fbLights.T_Glow(ADR(thinker^));
    90: // T_LightFlash
        GVL_Doom.fbLights.T_LightFlash(ADR(thinker^));
    91: // T_MoveCeiling
        GVL_Doom.fbCeilings.T_MoveCeiling(ADR(thinker^));
    92: // T_MoveFloor
        GVL_Doom.fbFloors.T_MoveFloor(ADR(thinker^));
    93: // T_PlatRaise
        GVL_Doom.fbLifts.T_PlatRaise(ADR(thinker^));
    94: // T_StrobeFlash
        GVL_Doom.fbLights.T_StrobeFlash(ADR(thinker^));
    95: // T_VerticalDoor
        GVL_Doom.fbDoors.T_VerticalDoor(ADR(thinker^));
END_CASE
''', None),
("method", "CheckLine", '''// ---- for every line in a block of the map. FALSE = stop
METHOD CheckLine : BOOL
VAR_INPUT
    nFunction : DINT;
    item : POINTER TO line_t;
END_VAR
''', '''CASE nFunction OF
    75: // PIT_AddLineIntercepts
        CheckLine := GVL_Doom.fbGeometry.PIT_AddLineIntercepts(item);
    78: // PIT_CheckLine
        CheckLine := GVL_Doom.fbMoves.PIT_CheckLine(item);
END_CASE
''', "BOOL"),
("method", "CheckThing", '''// ---- for every thing in a block of the map. FALSE = stop
METHOD CheckThing : BOOL
VAR_INPUT
    nFunction : DINT;
    item : POINTER TO mobj_t;
END_VAR
''', '''CASE nFunction OF
    76: // PIT_AddThingIntercepts
        CheckThing := GVL_Doom.fbGeometry.PIT_AddThingIntercepts(item);
    77: // PIT_ChangeSector
        CheckThing := GVL_Doom.fbMoves.PIT_ChangeSector(item);
    79: // PIT_CheckThing
        CheckThing := GVL_Doom.fbMoves.PIT_CheckThing(item);
    80: // PIT_RadiusAttack
        CheckThing := GVL_Doom.fbMoves.PIT_RadiusAttack(item);
    81: // PIT_StompThing
        CheckThing := GVL_Doom.fbMoves.PIT_StompThing(item);
    82: // PIT_VileCheck
        CheckThing := GVL_Doom.fbEnemies.PIT_VileCheck(item);
END_CASE
''', "BOOL"),
("method", "Traverse", '''// ---- for everything in the way, the nearest first. FALSE = stop
METHOD Traverse : BOOL
VAR_INPUT
    nFunction : DINT;
    item : POINTER TO intercept_t;
END_VAR
''', '''CASE nFunction OF
    83: // PTR_AimTraverse
        Traverse := GVL_Doom.fbMoves.PTR_AimTraverse(item);
    84: // PTR_ShootTraverse
        Traverse := GVL_Doom.fbMoves.PTR_ShootTraverse(item);
    85: // PTR_SlideTraverse
        Traverse := GVL_Doom.fbMoves.PTR_SlideTraverse(item);
    86: // PTR_UseTraverse
        Traverse := GVL_Doom.fbMoves.PTR_UseTraverse(item);
END_CASE
''', "BOOL"),
("fb", "FB_DoomBar", '''// The status bar with the face, and the red, yellow and green screens.
// Translated from id Software's st_stuff.c and st_lib.c (GPL version 2).
FUNCTION_BLOCK FB_DoomBar
VAR CONSTANT
    FACE_TURN : DINT := 3; // eight faces per health level: 3 x ahead, right, left, ouch, grin, angry
    FACE_OUCH : DINT := 5;
    FACE_GRIN : DINT := 6;
    FACE_ANGRY : DINT := 7;
    FACE_GOD : DINT := 40;
    FACE_DEAD : DINT := 41;
END_VAR
VAR
    pLink : POINTER TO ST_DoomLink;
    pDraw : POINTER TO FB_DoomDraw;
    nStarts : DINT;
    nReadyAmmo : DINT;
    arnKeyBox : ARRAY[0..2] OF DINT;
    arnHad : ARRAY[0..8] OF DINT; // weapons
    nFace : DINT;
    nFaceTime : DINT;
    nPriority : DINT; // 0 = looks around .. 9 = dead
    nOldHealth : DINT;
    nFireTime : DINT := -1;
    // ---- pictures
    nBar : DINT;
    nMinus : DINT;
    nPercent : DINT;
    nArmsBack : DINT;
    nFaceBack : DINT;
    arnBig : ARRAY[0..9] OF DINT;
    arnSmall : ARRAY[0..9] OF DINT;
    arnGrey : ARRAY[0..5] OF DINT;
    arnKeys : ARRAY[0..5] OF DINT;
    arnFaces : ARRAY[0..41] OF DINT;
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once: find the pictures
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
    pDrawer : POINTER TO FB_DoomDraw;
END_VAR
VAR
    i : DINT;
    j : DINT;
END_VAR
''', '''pLink := pShared;
pDraw := pDrawer;
nBar := pDraw^.Lump('STBAR');
nMinus := pDraw^.Lump('STTMINUS');
nPercent := pDraw^.Lump('STTPRCNT');
nArmsBack := pDraw^.Lump('STARMS');
nFaceBack := pDraw^.Lump('STFB0');
FOR i := 0 TO 9 DO
    arnBig[i] := pDraw^.Numbered('STTNUM0', i);
    arnSmall[i] := pDraw^.Numbered('STYSNUM0', i);
END_FOR
FOR i := 0 TO 5 DO
    arnGrey[i] := pDraw^.Numbered('STGNUM0', i + 2);
    arnKeys[i] := pDraw^.Numbered('STKEYS0', i);
END_FOR
FOR i := 0 TO 4 DO
    FOR j := 0 TO 2 DO
        arnFaces[i * 8 + j] := pDraw^.Numbered('STFST00', i * 10 + j);
    END_FOR
    arnFaces[i * 8 + 3] := pDraw^.Numbered('STFTR00', i * 10);
    arnFaces[i * 8 + 4] := pDraw^.Numbered('STFTL00', i * 10);
    arnFaces[i * 8 + 5] := pDraw^.Numbered('STFOUCH0', i);
    arnFaces[i * 8 + 6] := pDraw^.Numbered('STFEVL0', i);
    arnFaces[i * 8 + 7] := pDraw^.Numbered('STFKILL0', i);
END_FOR
arnFaces[FACE_GOD] := pDraw^.Lump('STFGOD0');
arnFaces[FACE_DEAD] := pDraw^.Lump('STFDEAD0');
''', None),
("method", "Tick", '''// ---- after every step of the game
METHOD Tick
VAR
    i : DINT;
    nRandom : DINT;
END_VAR
''', '''IF nStarts <> pLink^.nStarts THEN
    nStarts := pLink^.nStarts;
    nFace := 0;
    nOldHealth := -1;
    FOR i := 0 TO 8 DO
        arnHad[i] := pLink^.arnStartWeapons[i];
    END_FOR
END_IF
nRandom := DoomRandom(pLink);
nReadyAmmo := pLink^.nReadyAmmo;
FOR i := 0 TO 2 DO
    arnKeyBox[i] := -1;
    IF pLink^.arnCards[i] <> 0 THEN
        arnKeyBox[i] := i;
    END_IF
    IF pLink^.arnCards[i + 3] <> 0 THEN
        arnKeyBox[i] := i + 3;
    END_IF
END_FOR
ChooseFace(nRandom);
nOldHealth := pLink^.nHealth;
''', None),
("method", "Pain", '''// ---- the first face for the health of now
METHOD PRIVATE Pain : DINT
''', '''Pain := (100 - MIN(pLink^.nHealth, 100)) * 5 / 101 * 8;
''', "DINT"),
("method", "ChooseFace", '''// ---- which face? A more important one replaces a less important one
METHOD PRIVATE ChooseFace
VAR_INPUT
    nRandom : DINT;
END_VAR
VAR
    i : DINT;
    xNew : BOOL;
    xRight : BOOL;
    dwEnemy : DWORD;
    dwTurn : DWORD;
END_VAR
''', '''IF (nPriority < 10) AND (pLink^.nHealth = 0) THEN
    nPriority := 9;
    nFace := FACE_DEAD;
    nFaceTime := 1;
END_IF

// A new weapon
IF (nPriority < 9) AND (pLink^.nBonus <> 0) THEN
    FOR i := 0 TO 8 DO
        IF arnHad[i] <> pLink^.arnWeapons[i] THEN
            xNew := TRUE;
            arnHad[i] := pLink^.arnWeapons[i];
        END_IF
    END_FOR
    IF xNew THEN
        nPriority := 8;
        nFaceTime := 70;
        nFace := Pain() + FACE_GRIN;
    END_IF
END_IF

// Hurt by an enemy: look at it
IF (nPriority < 8) AND (pLink^.nDamage <> 0) AND (pLink^.nAttacked <> 0) THEN
    nPriority := 7;
    nFaceTime := 35;
    IF pLink^.nHealth - nOldHealth > 20 THEN
        nFace := Pain() + FACE_OUCH;
    ELSE
        dwEnemy := DoomAngle(pLink^.pArcTan, pLink^.nAttackerX - pLink^.nX, pLink^.nAttackerY - pLink^.nY);
        IF dwEnemy > pLink^.dwAngle THEN
            dwTurn := dwEnemy - pLink^.dwAngle;
            xRight := dwTurn > 16#80000000;
        ELSE
            dwTurn := pLink^.dwAngle - dwEnemy;
            xRight := dwTurn <= 16#80000000;
        END_IF
        IF dwTurn < 16#20000000 THEN
            nFace := Pain() + FACE_ANGRY;
        ELSIF xRight THEN
            nFace := Pain() + FACE_TURN;
        ELSE
            nFace := Pain() + FACE_TURN + 1;
        END_IF
    END_IF
END_IF

// Hurt by something else
IF (nPriority < 7) AND (pLink^.nDamage <> 0) THEN
    nFaceTime := 35;
    IF pLink^.nHealth - nOldHealth > 20 THEN
        nPriority := 7;
        nFace := Pain() + FACE_OUCH;
    ELSE
        nPriority := 6;
        nFace := Pain() + FACE_ANGRY;
    END_IF
END_IF

// Firing for a long time
IF nPriority < 6 THEN
    IF pLink^.nFiring = 0 THEN
        nFireTime := -1;
    ELSIF nFireTime = -1 THEN
        nFireTime := 70;
    ELSE
        nFireTime := nFireTime - 1;
        IF nFireTime = 0 THEN
            nPriority := 5;
            nFace := Pain() + FACE_ANGRY;
            nFaceTime := 1;
            nFireTime := 1;
        END_IF
    END_IF
END_IF

IF (nPriority < 5) AND (pLink^.nGod <> 0) THEN
    nPriority := 4;
    nFace := FACE_GOD;
    nFaceTime := 1;
END_IF

// Nothing special: look around
IF nFaceTime = 0 THEN
    nFace := Pain() + nRandom MOD 3;
    nFaceTime := 17;
    nPriority := 0;
END_IF
nFaceTime := nFaceTime - 1;
''', None),
("method", "Palette", '''// ---- which of the 14 palettes: 0 = normal, 1..8 = red, 9..12 = yellow, 13 = green
METHOD Palette : DINT
VAR
    n : DINT;
END_VAR
''', '''n := pLink^.nDamage;
IF pLink^.nStrength <> 0 THEN
    n := MAX(n, 12 - pLink^.nStrength / 64);
END_IF
IF n <> 0 THEN
    Palette := MIN((n + 7) / 8, 7) + 1;
ELSIF pLink^.nBonus <> 0 THEN
    Palette := MIN((pLink^.nBonus + 7) / 8, 3) + 9;
ELSIF (pLink^.nSuit > 128) OR (pLink^.nSuit / 8 MOD 2 = 1) THEN
    Palette := 13;
ELSE
    Palette := 0;
END_IF
''', "DINT"),
("method", "DrawNumber", '''// ---- a number, nX is the right side
METHOD PRIVATE DrawNumber
VAR_INPUT
    nNumber : DINT;
    nX : DINT;
    nY : DINT;
    xBig : BOOL;
END_VAR
VAR
    i : DINT;
    nPatch : DINT;
    xMinus : BOOL;
END_VAR
''', '''IF nNumber < 0 THEN
    xMinus := TRUE;
    nNumber := MIN(-nNumber, 99);
END_IF
FOR i := 1 TO 3 DO
    IF xBig THEN
        nPatch := arnBig[nNumber MOD 10];
        nX := nX - pDraw^.Size(arnBig[0], 0); // all as wide as the 0
    ELSE
        nPatch := arnSmall[nNumber MOD 10];
        nX := nX - pDraw^.Size(arnSmall[0], 0);
    END_IF
    pDraw^.Patch(nPatch, nX, nY);
    nNumber := nNumber / 10;
    IF nNumber = 0 THEN
        EXIT;
    END_IF
END_FOR
IF xMinus THEN
    pDraw^.Patch(nMinus, nX - 8, nY);
END_IF
''', None),
("method", "Draw", '''// ---- draw the whole bar
METHOD Draw
VAR
    i : DINT;
    nY : DINT;
END_VAR
''', '''pDraw^.Patch(nBar, 0, 168);
IF nReadyAmmo < 4 THEN
    DrawNumber(pLink^.arnAmmo[nReadyAmmo], 44, 171, TRUE);
END_IF
FOR i := 0 TO 3 DO
    CASE i OF
        2:
            nY := 191;
        3:
            nY := 185;
    ELSE
        nY := 173 + i * 6;
    END_CASE
    DrawNumber(pLink^.arnAmmo[i], 288, nY, FALSE);
    DrawNumber(pLink^.arnMaxAmmo[i], 314, nY, FALSE);
END_FOR
pDraw^.Patch(nPercent, 90, 171);
DrawNumber(pLink^.nHealth, 90, 171, TRUE);
pDraw^.Patch(nPercent, 221, 171);
DrawNumber(pLink^.nArmor, 221, 171, TRUE);
pDraw^.Patch(nArmsBack, 104, 168);
FOR i := 0 TO 5 DO
    IF pLink^.arnWeapons[i + 1] <> 0 THEN
        pDraw^.Patch(arnSmall[i + 2], 111 + i MOD 3 * 12, 172 + i / 3 * 10);
    ELSE
        pDraw^.Patch(arnGrey[i], 111 + i MOD 3 * 12, 172 + i / 3 * 10);
    END_IF
END_FOR
IF pLink^.nNetGame <> 0 THEN
    pDraw^.Patch(nFaceBack, 143, 168);
END_IF
pDraw^.Patch(arnFaces[nFace], 143, 168);
FOR i := 0 TO 2 DO
    IF arnKeyBox[i] >= 0 THEN
        pDraw^.Patch(arnKeys[arnKeyBox[i]], 239, 171 + i * 10);
    END_IF
END_FOR
''', None),
("fb", "FB_DoomCeilings", '''// Moving ceilings.
// Translated from id Software's p_ceilng.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomCeilings
''', '''
''', None),
("method", "T_MoveCeiling", '''METHOD T_MoveCeiling
VAR_INPUT
    ceiling : POINTER TO ceiling_t;
END_VAR
VAR
    res : DINT;
END_VAR
''', '''CASE ceiling^.direction OF
    0:
        ;
    1:
        // IN STASIS
        // UP
        res := GVL_Doom.fbFloors.T_MovePlane(ceiling^.sector, ceiling^.speed, ceiling^.topheight, FALSE, 1, ceiling^.direction);
        IF (GVL_Doom.leveltime MOD 8 = 0) AND (ceiling^.kind <> GVL_DoomC.SILENT_CRUSH_AND_RAISE) THEN
            GVL_Doom.fbSounds.S_StartSound(ADR(ceiling^.sector^.soundorg), GVL_DoomC.SFX_STNMOV);
        END_IF
        // ?
        IF res = GVL_DoomC.PASTDEST THEN
            CASE ceiling^.kind OF
                1: // RAISE_TO_HIGHEST
                    P_RemoveActiveCeiling(ceiling);
                5, 4, 3: // SILENT_CRUSH_AND_RAISE, FAST_CRUSH_AND_RAISE, CRUSH_AND_RAISE
                    IF ceiling^.kind = GVL_DoomC.SILENT_CRUSH_AND_RAISE THEN
                        GVL_Doom.fbSounds.S_StartSound(ADR(ceiling^.sector^.soundorg), GVL_DoomC.SFX_PSTOP);
                    END_IF
                    ceiling^.direction := -1;
            END_CASE
        END_IF
    -1:
        // DOWN
        res := GVL_Doom.fbFloors.T_MovePlane(ceiling^.sector, ceiling^.speed, ceiling^.bottomheight, ceiling^.xCrush, 1, ceiling^.direction);
        IF (GVL_Doom.leveltime MOD 8 = 0) AND (ceiling^.kind <> GVL_DoomC.SILENT_CRUSH_AND_RAISE) THEN
            GVL_Doom.fbSounds.S_StartSound(ADR(ceiling^.sector^.soundorg), GVL_DoomC.SFX_STNMOV);
        END_IF
        IF res = GVL_DoomC.PASTDEST THEN
            CASE ceiling^.kind OF
                5, 3: // SILENT_CRUSH_AND_RAISE, CRUSH_AND_RAISE
                    IF ceiling^.kind = GVL_DoomC.SILENT_CRUSH_AND_RAISE THEN
                        GVL_Doom.fbSounds.S_StartSound(ADR(ceiling^.sector^.soundorg), GVL_DoomC.SFX_PSTOP);
                    END_IF
                    ceiling^.speed := GVL_DoomC.CEILSPEED;
                    ceiling^.direction := 1;
                4: // FAST_CRUSH_AND_RAISE
                    ceiling^.direction := 1;
                2, 0: // LOWER_AND_CRUSH, LOWER_TO_FLOOR
                    P_RemoveActiveCeiling(ceiling);
            END_CASE
        ELSE
            // ( res != pastdest )
            IF res = GVL_DoomC.CRUSHED THEN
                CASE ceiling^.kind OF
                    5, 3, 2: // SILENT_CRUSH_AND_RAISE, CRUSH_AND_RAISE, LOWER_AND_CRUSH
                        ceiling^.speed := GVL_DoomC.CEILSPEED / 8;
                END_CASE
            END_IF
        END_IF
END_CASE
''', None),
("method", "EV_DoCeiling", '''// Move a ceiling up/down and all around!
METHOD EV_DoCeiling : DINT
VAR_INPUT
    line : POINTER TO line_t;
    kind : DINT;
END_VAR
VAR
    secnum : DINT;
    rtn : DINT;
    sec : POINTER TO sector_t;
    ceiling : POINTER TO ceiling_t;
END_VAR
''', '''secnum := -1;
rtn := 0;
// Reactivate in-stasis ceilings...for certain types.
CASE kind OF
    4, 5, 3: // FAST_CRUSH_AND_RAISE, SILENT_CRUSH_AND_RAISE, CRUSH_AND_RAISE
        P_ActivateInStasisCeiling(line);
END_CASE
WHILE TRUE DO
    secnum := GVL_Doom.fbSpecials.P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    sec := ADR(GVL_Doom.sectors[secnum]);
    IF sec^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    // new door thinker
    rtn := 1;
    GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(ceiling_t)));
    ceiling := ADR(GVL_Doom.pTaken^);
    GVL_Doom.fbThinkers.P_AddThinker(ADR(ceiling^.thinker));
    sec^.specialdata := ADR(ceiling^);
    ceiling^.thinker.func := GVL_DoomC.F_T_MOVE_CEILING;
    ceiling^.sector := sec;
    ceiling^.xCrush := FALSE;
    CASE kind OF
        4: // FAST_CRUSH_AND_RAISE
            ceiling^.xCrush := TRUE;
            ceiling^.topheight := sec^.ceilingheight;
            ceiling^.bottomheight := sec^.floorheight + 8 * GVL_DoomC.FRACUNIT;
            ceiling^.direction := -1;
            ceiling^.speed := GVL_DoomC.CEILSPEED * 2;
        5, 3: // SILENT_CRUSH_AND_RAISE, CRUSH_AND_RAISE
            ceiling^.xCrush := TRUE;
            ceiling^.topheight := sec^.ceilingheight;
            ceiling^.bottomheight := sec^.floorheight;
            IF kind <> GVL_DoomC.LOWER_TO_FLOOR THEN
                ceiling^.bottomheight := ceiling^.bottomheight + 8 * GVL_DoomC.FRACUNIT;
            END_IF
            ceiling^.direction := -1;
            ceiling^.speed := GVL_DoomC.CEILSPEED;
        2, 0: // LOWER_AND_CRUSH, LOWER_TO_FLOOR
            ceiling^.bottomheight := sec^.floorheight;
            IF kind <> GVL_DoomC.LOWER_TO_FLOOR THEN
                ceiling^.bottomheight := ceiling^.bottomheight + 8 * GVL_DoomC.FRACUNIT;
            END_IF
            ceiling^.direction := -1;
            ceiling^.speed := GVL_DoomC.CEILSPEED;
        1: // RAISE_TO_HIGHEST
            ceiling^.topheight := GVL_Doom.fbSpecials.P_FindHighestCeilingSurrounding(sec);
            ceiling^.direction := 1;
            ceiling^.speed := GVL_DoomC.CEILSPEED;
    END_CASE
    ceiling^.tag := INT_TO_DINT(sec^.tag);
    ceiling^.kind := kind;
    P_AddActiveCeiling(ceiling);
END_WHILE
EV_DoCeiling := rtn;
''', "DINT"),
("method", "P_AddActiveCeiling", '''// Add an active ceiling
METHOD P_AddActiveCeiling
VAR_INPUT
    c : POINTER TO ceiling_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXCEILINGS - 1 DO
    IF GVL_Doom.arActiveceilings[i] = 0 THEN
        GVL_Doom.arActiveceilings[i] := c;
        RETURN;
    END_IF
END_FOR
''', None),
("method", "P_RemoveActiveCeiling", '''// Remove a ceiling's thinker
METHOD P_RemoveActiveCeiling
VAR_INPUT
    c : POINTER TO ceiling_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXCEILINGS - 1 DO
    IF GVL_Doom.arActiveceilings[i] = c THEN
        GVL_Doom.arActiveceilings[i]^.sector^.specialdata := 0;
        GVL_Doom.fbThinkers.P_RemoveThinker(ADR(GVL_Doom.arActiveceilings[i]^.thinker));
        GVL_Doom.arActiveceilings[i] := 0;
        EXIT;
    END_IF
END_FOR
''', None),
("method", "P_ActivateInStasisCeiling", '''// Restart a ceiling that's in-stasis
METHOD P_ActivateInStasisCeiling
VAR_INPUT
    line : POINTER TO line_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXCEILINGS - 1 DO
    IF GVL_Doom.arActiveceilings[i] <> 0 AND_THEN GVL_Doom.arActiveceilings[i]^.tag = INT_TO_DINT(line^.tag) AND_THEN GVL_Doom.arActiveceilings[i]^.direction = 0 THEN
        GVL_Doom.arActiveceilings[i]^.direction := GVL_Doom.arActiveceilings[i]^.olddirection;
        GVL_Doom.arActiveceilings[i]^.thinker.func := GVL_DoomC.F_T_MOVE_CEILING;
    END_IF
END_FOR
''', None),
("method", "EV_CeilingCrushStop", '''// Stop a ceiling from crushing!
METHOD EV_CeilingCrushStop : DINT
VAR_INPUT
    line : POINTER TO line_t;
END_VAR
VAR
    i : DINT;
    rtn : DINT;
END_VAR
''', '''rtn := 0;
FOR i := 0 TO GVL_DoomC.MAXCEILINGS - 1 DO
    IF GVL_Doom.arActiveceilings[i] <> 0 AND_THEN GVL_Doom.arActiveceilings[i]^.tag = INT_TO_DINT(line^.tag) AND_THEN GVL_Doom.arActiveceilings[i]^.direction <> 0 THEN
        GVL_Doom.arActiveceilings[i]^.olddirection := GVL_Doom.arActiveceilings[i]^.direction;
        GVL_Doom.arActiveceilings[i]^.thinker.func := 0;
        // in-stasis
        GVL_Doom.arActiveceilings[i]^.direction := 0;
        rtn := 1;
    END_IF
END_FOR
EV_CeilingCrushStop := rtn;
''', "DINT"),
("fb", "FB_DoomCheats", '''// The cheats.
// Translated from id Software's st_stuff.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomCheats
VAR
    arnRead : ARRAY[0..15] OF DINT; // how many letters of each cheat were typed
    arnParamsRead : ARRAY[0..15] OF DINT;
    arnParam : ARRAY[0..31] OF DINT;
END_VAR
''', '''
''', None),
("method", "ST_Responder", '''// Respond to keyboard input events,
// intercept cheats.
METHOD ST_Responder : BOOL
VAR_INPUT
    ev : POINTER TO event_t;
END_VAR
VAR
    i : DINT;
    musnum : DINT;
    plyr : POINTER TO player_t;
END_VAR
''', '''IF ev^.kind <> GVL_DoomC.EV_KEYDOWN THEN
    ST_Responder := FALSE;
    RETURN;
END_IF
plyr := ADR(GVL_Doom.arPlayers[GVL_Doom.statusplayer]);
IF NOT GVL_Doom.xNetgame AND_THEN GVL_Doom.gameskill <> GVL_DoomC.SK_NIGHTMARE THEN
    // 'dqd' cheat for toggleable god mode
    IF cht_Check(GVL_DoomC.CHT_GOD, ev^.data2) THEN
        plyr^.cheats := plyr^.cheats XOR GVL_DoomC.CF_GODMODE;
        IF (plyr^.cheats AND GVL_DoomC.CF_GODMODE) <> 0 THEN
            IF plyr^.mo <> 0 THEN
                plyr^.mo^.health := 100;
            END_IF
            plyr^.health := GVL_DoomC.DEH_GOD_MODE_HEALTH;
            plyr^.message := 'Degreelessness Mode On';
        ELSE
            plyr^.message := 'Degreelessness Mode Off';
        END_IF
    // 'fa' cheat for killer fucking arsenal
    ELSIF cht_Check(GVL_DoomC.CHT_AMMONOKEY, ev^.data2) THEN
        ST_GiveAll(plyr, GVL_DoomC.DEH_IDFA_ARMOR, GVL_DoomC.DEH_IDFA_ARMOR_CLASS);
        plyr^.message := 'Ammo (no keys) Added';
    // 'kfa' cheat for key full ammo
    ELSIF cht_Check(GVL_DoomC.CHT_AMMO, ev^.data2) THEN
        ST_GiveAll(plyr, GVL_DoomC.DEH_IDKFA_ARMOR, GVL_DoomC.DEH_IDKFA_ARMOR_CLASS);
        FOR i := 0 TO GVL_DoomC.NUMCARDS - 1 DO
            plyr^.arxCards[i] := TRUE;
        END_FOR
        plyr^.message := 'Very Happy Ammo Added';
    // 'mus' cheat for changing music
    ELSIF cht_Check(GVL_DoomC.CHT_MUS, ev^.data2) THEN
        plyr^.message := 'Music Change';
        // Note: The original v1.9 had a bug that tried to play back
        // the Doom II music regardless of gamemode.  This was fixed
        // in the Ultimate Doom executable so that it would work for
        // the Doom 1 music as well.
        IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL OR_ELSE GVL_Doom.gameversion < GVL_DoomC.EXE_ULTIMATE THEN
            musnum := (cht_Param(GVL_DoomC.CHT_MUS, 0) - 48) * 10 + cht_Param(GVL_DoomC.CHT_MUS, 1) - 48;
            IF musnum > 35 THEN
                plyr^.message := 'IMPOSSIBLE SELECTION';
            ELSE
                GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_RUNNIN + musnum - 1, TRUE);
            END_IF
        ELSE
            musnum := (cht_Param(GVL_DoomC.CHT_MUS, 0) - 49) * 9 + cht_Param(GVL_DoomC.CHT_MUS, 1) - 49;
            IF musnum > 31 THEN
                plyr^.message := 'IMPOSSIBLE SELECTION';
            ELSE
                GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_E1M1 + musnum, TRUE);
            END_IF
        END_IF
    // Noclip cheat.
    // For Doom 1, use the idspipsopd cheat; for all others, use
    // idclip
    ELSIF (GVL_Doom.logical_gamemission = GVL_DoomC.DOOM1 AND_THEN cht_Check(GVL_DoomC.CHT_NOCLIP, ev^.data2)) OR_ELSE (GVL_Doom.logical_gamemission <> GVL_DoomC.DOOM1 AND_THEN cht_Check(GVL_DoomC.CHT_COMMERCIAL_NOCLIP, ev^.data2)) THEN
        plyr^.cheats := plyr^.cheats XOR GVL_DoomC.CF_NOCLIP;
        IF (plyr^.cheats AND GVL_DoomC.CF_NOCLIP) <> 0 THEN
            plyr^.message := 'No Clipping Mode ON';
        ELSE
            plyr^.message := 'No Clipping Mode OFF';
        END_IF
    END_IF
    // 'behold?' power-up cheats
    FOR i := 0 TO 5 DO
        IF cht_Check(GVL_DoomC.CHT_POWERUPV + i, ev^.data2) THEN
            IF plyr^.arPowers[i] = 0 THEN
                GVL_Doom.fbDamage.P_GivePower(plyr, i);
            ELSIF i <> GVL_DoomC.PW_STRENGTH THEN
                plyr^.arPowers[i] := 1;
            ELSE
                plyr^.arPowers[i] := 0;
            END_IF
            plyr^.message := 'Power-up Toggled';
        END_IF
    END_FOR
    // 'behold' power-up menu
    IF cht_Check(GVL_DoomC.CHT_POWERUP, ev^.data2) THEN
        plyr^.message := 'inVuln, Str, Inviso, Rad, Allmap, or Lite-amp';
    // 'choppers' invulnerability & chainsaw
    ELSIF cht_Check(GVL_DoomC.CHT_CHOPPERS, ev^.data2) THEN
        plyr^.arxWeaponowned[GVL_DoomC.WP_CHAINSAW] := TRUE;
        plyr^.arPowers[GVL_DoomC.PW_INVULNERABILITY] := 1;
        plyr^.message := '... doesn$'t suck - GM';
    // 'mypos' for player position
    ELSIF cht_Check(GVL_DoomC.CHT_MYPOS, ev^.data2) THEN
        cht_Position(plyr);
    END_IF
END_IF
// 'clev' change-level cheat
IF NOT GVL_Doom.xNetgame AND_THEN cht_Check(GVL_DoomC.CHT_CLEV, ev^.data2) THEN
    ST_Warp(cht_Param(GVL_DoomC.CHT_CLEV, 0) - 48, cht_Param(GVL_DoomC.CHT_CLEV, 1) - 48, plyr);
END_IF
ST_Responder := FALSE;
''', "BOOL"),
("method", "ST_GiveAll", '''// All weapons and full ammo
METHOD ST_GiveAll
VAR_INPUT
    plyr : POINTER TO player_t;
    armor : DINT;
    armortype : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''plyr^.armorpoints := armor;
plyr^.armortype := armortype;
FOR i := 0 TO GVL_DoomC.NUMWEAPONS - 1 DO
    plyr^.arxWeaponowned[i] := TRUE;
END_FOR
FOR i := 0 TO GVL_DoomC.NUMAMMO - 1 DO
    plyr^.arAmmo[i] := plyr^.arMaxammo[i];
END_FOR
''', None),
("method", "ST_Warp", '''// Go to another level, when it exists
METHOD ST_Warp
VAR_INPUT
    first : DINT;
    second : DINT;
    plyr : POINTER TO player_t;
END_VAR
VAR
    epsd : DINT;
    map : DINT;
END_VAR
''', '''IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    epsd := 1;
    map := first * 10 + second;
ELSE
    epsd := first;
    map := second;
END_IF
// Chex.exe always warps to episode 1.
IF GVL_Doom.gameversion = GVL_DoomC.EXE_CHEX THEN
    epsd := 1;
END_IF
// Catch invalid maps.
IF epsd < 1 OR_ELSE map < 1 THEN
    RETURN;
END_IF
// Ohmygod - this is not going to work.
IF GVL_Doom.gamemode = GVL_DoomC.RETAIL AND_THEN (epsd > 4 OR_ELSE map > 9) THEN
    RETURN;
END_IF
IF GVL_Doom.gamemode = GVL_DoomC.REGISTERED AND_THEN (epsd > 3 OR_ELSE map > 9) THEN
    RETURN;
END_IF
IF GVL_Doom.gamemode = GVL_DoomC.SHAREWARE AND_THEN (epsd > 1 OR_ELSE map > 9) THEN
    RETURN;
END_IF
// The source release has this check as map > 34. However, Vanilla
// Doom allows IDCLEV up to MAP40 even though it normally crashes.
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL AND_THEN (epsd > 1 OR_ELSE map > 40) THEN
    RETURN;
END_IF
// So be it.
plyr^.message := 'Changing Level...';
GVL_Doom.fbGame.G_DeferedInitNew(GVL_Doom.gameskill, epsd, map);
''', None),
("method", "cht_Check", '''// Is this key the last one of a cheat? The numbers are in GVL_DoomC.cht_...
METHOD cht_Check : BOOL
VAR_INPUT
    nCheat : DINT;
    nKey : DINT;
END_VAR
VAR
    nWanted : DINT;
    nParams : DINT;
END_VAR
''', '''cht_Check := FALSE;
nWanted := BYTE_TO_DINT(GVL_DoomTables.arCheats[nCheat][arnRead[nCheat]]);
nParams := 0;
IF (nCheat = GVL_DoomC.CHT_MUS) OR (nCheat = GVL_DoomC.CHT_CLEV) THEN
    nParams := 2;
END_IF
IF nWanted <> 0 THEN
    // still reading characters from the cheat code
    // and verifying.  reset back to the beginning
    // if a key is wrong
    IF nKey = nWanted THEN
        arnRead[nCheat] := arnRead[nCheat] + 1;
    ELSE
        arnRead[nCheat] := 0;
    END_IF
    arnParamsRead[nCheat] := 0;
ELSIF arnParamsRead[nCheat] < nParams THEN
    // we have passed the end of the cheat sequence and are
    // entering parameters now
    arnParam[nCheat * 2 + arnParamsRead[nCheat]] := nKey;
    arnParamsRead[nCheat] := arnParamsRead[nCheat] + 1;
END_IF
IF (GVL_DoomTables.arCheats[nCheat][arnRead[nCheat]] = 0) AND (arnParamsRead[nCheat] >= nParams) THEN
    arnRead[nCheat] := 0;
    arnParamsRead[nCheat] := 0;
    cht_Check := TRUE;
END_IF
''', "BOOL"),
("method", "cht_Param", '''// The keys after the cheat, such as the 2 numbers of a level
METHOD cht_Param : DINT
VAR_INPUT
    nCheat : DINT;
    n : DINT;
END_VAR
''', '''cht_Param := arnParam[nCheat * 2 + n];
''', "DINT"),
("method", "cht_Position", '''// Shows where the player is
METHOD cht_Position
VAR_INPUT
    plyr : POINTER TO player_t;
END_VAR
VAR
    sText : STRING(80);
END_VAR
''', '''sText := CONCAT('ang=0x', Hex(plyr^.mo^.angle));
sText := CONCAT(sText, ';x,y=(0x');
sText := CONCAT(sText, Hex(DINT_TO_DWORD(plyr^.mo^.x)));
sText := CONCAT(sText, ',0x');
sText := CONCAT(sText, Hex(DINT_TO_DWORD(plyr^.mo^.y)));
sText := CONCAT(sText, ')');
plyr^.message := sText;
''', None),
("method", "Hex", '''// A number in hexadecimal, without zeros in front
METHOD PRIVATE Hex : STRING(8)
VAR_INPUT
    dwValue : DWORD;
END_VAR
VAR
    i : DINT;
    n : DINT;
    nDigit : DINT;
    sResult : STRING(8);
END_VAR
''', '''n := 0;
FOR i := 7 TO 0 BY -1 DO
    nDigit := DWORD_TO_DINT(SHR(dwValue, i * 4) AND 15);
    IF (nDigit <> 0) OR (n > 0) OR (i = 0) THEN
        IF nDigit < 10 THEN
            sResult[n] := DINT_TO_BYTE(48 + nDigit);
        ELSE
            sResult[n] := DINT_TO_BYTE(87 + nDigit);
        END_IF
        n := n + 1;
    END_IF
END_FOR
sResult[n] := 0;
Hex := sResult;
''', "STRING"),
("fb", "FB_DoomClock", '''// Step 1: DOOM's clock and key queue. One call of Tick is one game step,
// after that NextKey gives the keys of that step.
FUNCTION_BLOCK FB_DoomClock
VAR_INPUT
    pLink : POINTER TO ST_DoomLink;
END_VAR
VAR_OUTPUT
    xDue : BOOL; // the next step may start
    nKey : DINT; // from NextKey
    xDown : BOOL;
    nTyped : DINT; // the letter
END_VAR
VAR CONSTANT
    STEPS : LINT := 35; // per second
END_VAR
VAR
    liNow : LINT;
    liNext : LINT;
    arSent : ARRAY[0..31] OF BYTE; // keys the game knows as held down
    arQueue : ARRAY[0..255] OF BYTE;
    arxQueueDown : ARRAY[0..255] OF BOOL;
    arPressed : ARRAY[0..31] OF BYTE; // pressed in this step
    dwIn : DWORD;
    dwOut : DWORD;
    nTaken : DINT; // keys in this step
    xShift : BOOL;
END_VAR
''', '''ReadKeys();
liNow := LTIME_TO_LINT(LTIME());
xDue := liNow >= liNext;
''', None),
("method", "ReadKeys", '''// ---- compare the held keys with the last time, put changes in the queue
METHOD PRIVATE ReadKeys
VAR
    i : DINT;
    nBit : DINT;
    byChange : BYTE;
    byMask : BYTE;
END_VAR
''', '''FOR i := 0 TO 31 DO
    byChange := GVL_DoomGame.arKeys[i] XOR arSent[i];
    IF byChange <> 0 THEN
        byMask := 1;
        FOR nBit := 0 TO 7 DO
            IF ((byChange AND byMask) <> 0) AND (dwIn - dwOut < 256) THEN
                arQueue[DWORD_TO_DINT(dwIn AND 255)] := DINT_TO_BYTE(i * 8 + nBit);
                arxQueueDown[DWORD_TO_DINT(dwIn AND 255)] := (GVL_DoomGame.arKeys[i] AND byMask) <> 0;
                arSent[i] := arSent[i] XOR byMask;
                dwIn := dwIn + 1;
            END_IF
            byMask := SHL(byMask, 1);
        END_FOR
    END_IF
END_FOR
''', None),
("method", "Tick", '''// ---- start one game step: move the clock
METHOD Tick
VAR
    i : DINT;
END_VAR
''', '''liNext := liNext + 1000000000 / STEPS;
IF liNext + 100000000 < liNow THEN
    liNext := liNow; // far behind: do not rush
END_IF
pLink^.nTic := pLink^.nTic + 1;
FOR i := 0 TO 31 DO
    arPressed[i] := 0;
END_FOR
nTaken := 0;
''', None),
("method", "NextKey", '''// ---- take the next key of this step out of the queue. FALSE = no more
METHOD NextKey : BOOL
VAR
    byMask : BYTE;
END_VAR
''', '''NextKey := FALSE;
IF (dwIn = dwOut) OR (nTaken = 32) THEN
    RETURN;
END_IF
nKey := BYTE_TO_DINT(arQueue[DWORD_TO_DINT(dwOut AND 255)]);
xDown := arxQueueDown[DWORD_TO_DINT(dwOut AND 255)];
byMask := SHL(BYTE#1, nKey MOD 8);
IF xDown THEN
    arPressed[nKey / 8] := arPressed[nKey / 8] OR byMask;
ELSIF (arPressed[nKey / 8] AND byMask) <> 0 THEN
    RETURN; // a quick tap must last at least one step, or DOOM misses it
END_IF
IF nKey = 182 THEN
    xShift := xDown;
END_IF
nTyped := Typed();
dwOut := dwOut + 1;
nTaken := nTaken + 1;
NextKey := TRUE;
''', "BOOL"),
("method", "Typed", '''// ---- which letter does this key type?
METHOD PRIVATE Typed : DINT
VAR
    i : DINT;
    sPlain : STRING(30) := '1234567890-=[];$',./`';
    sShift : STRING(30) := '!@#$$%^&*()_+[]:"<>?$'';
END_VAR
''', '''CASE nKey OF
    160:
        Typed := 44; // comma, also a step to the left
    161:
        Typed := 46; // point, also a step to the right
    162:
        Typed := 32; // space, also opens doors
ELSE
    Typed := nKey;
END_CASE
IF xShift THEN
    IF (Typed >= 97) AND (Typed <= 122) THEN
        Typed := Typed - 32;
    ELSE
        FOR i := 0 TO 20 DO
            IF BYTE_TO_DINT(sPlain[i]) = Typed THEN
                Typed := BYTE_TO_DINT(sShift[i]);
                EXIT;
            END_IF
        END_FOR
    END_IF
END_IF
''', "DINT"),
("fb", "FB_DoomDamage", '''// Damage, kills and picking up items.
// Translated from id Software's p_inter.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomDamage
''', '''
''', None),
("method", "P_GiveAmmo", '''// GET STUFF
// Num is the number of clip loads,
// not the individual count (0= 1/2 clip).
// Returns false if the ammo can't be picked up at all
METHOD P_GiveAmmo : BOOL
VAR_INPUT
    player : POINTER TO player_t;
    ammo : DINT;
    num : DINT;
END_VAR
VAR
    oldammo : DINT;
END_VAR
''', '''IF ammo = GVL_DoomC.AM_NOAMMO THEN
    P_GiveAmmo := FALSE;
    RETURN;
END_IF
IF ammo > GVL_DoomC.NUMAMMO THEN
    GVL_Doom.sError := 'P_GiveAmmo: bad type';
    RETURN;
END_IF
IF player^.arAmmo[ammo] = player^.arMaxammo[ammo] THEN
    P_GiveAmmo := FALSE;
    RETURN;
END_IF
IF num <> 0 THEN
    num := num * GVL_Doom.arClipammo[ammo];
ELSE
    num := GVL_Doom.arClipammo[ammo] / 2;
END_IF
IF GVL_Doom.gameskill = GVL_DoomC.SK_BABY OR_ELSE GVL_Doom.gameskill = GVL_DoomC.SK_NIGHTMARE THEN
    // give double ammo in trainer mode,
    // you'll need in nightmare
    num := num * 2;
END_IF
oldammo := player^.arAmmo[ammo];
player^.arAmmo[ammo] := player^.arAmmo[ammo] + num;
IF player^.arAmmo[ammo] > player^.arMaxammo[ammo] THEN
    player^.arAmmo[ammo] := player^.arMaxammo[ammo];
END_IF
// If non zero ammo,
// don't change up weapons,
// player was lower on purpose.
IF oldammo <> 0 THEN
    P_GiveAmmo := TRUE;
    RETURN;
END_IF
// We were down to zero,
// so select a new weapon.
// Preferences are not user selectable.
CASE ammo OF
    0: // AM_CLIP
        IF player^.readyweapon = GVL_DoomC.WP_FIST THEN
            IF player^.arxWeaponowned[GVL_DoomC.WP_CHAINGUN] THEN
                player^.pendingweapon := GVL_DoomC.WP_CHAINGUN;
            ELSE
                player^.pendingweapon := GVL_DoomC.WP_PISTOL;
            END_IF
        END_IF
    1: // AM_SHELL
        IF player^.readyweapon = GVL_DoomC.WP_FIST OR_ELSE player^.readyweapon = GVL_DoomC.WP_PISTOL THEN
            IF player^.arxWeaponowned[GVL_DoomC.WP_SHOTGUN] THEN
                player^.pendingweapon := GVL_DoomC.WP_SHOTGUN;
            END_IF
        END_IF
    2: // AM_CELL
        IF player^.readyweapon = GVL_DoomC.WP_FIST OR_ELSE player^.readyweapon = GVL_DoomC.WP_PISTOL THEN
            IF player^.arxWeaponowned[GVL_DoomC.WP_PLASMA] THEN
                player^.pendingweapon := GVL_DoomC.WP_PLASMA;
            END_IF
        END_IF
    3: // AM_MISL
        IF player^.readyweapon = GVL_DoomC.WP_FIST THEN
            IF player^.arxWeaponowned[GVL_DoomC.WP_MISSILE] THEN
                player^.pendingweapon := GVL_DoomC.WP_MISSILE;
            END_IF
        END_IF
END_CASE
P_GiveAmmo := TRUE;
''', "BOOL"),
("method", "P_GiveWeapon", '''// The weapon name may have a MF_DROPPED flag ored in.
METHOD P_GiveWeapon : BOOL
VAR_INPUT
    player : POINTER TO player_t;
    weapon : DINT;
    xDropped : BOOL;
END_VAR
VAR
    xGaveammo : BOOL;
    xGaveweapon : BOOL;
END_VAR
''', '''IF GVL_Doom.xNetgame AND_THEN GVL_Doom.deathmatch <> 2 AND_THEN NOT xDropped THEN
    // leave placed weapons forever on net games
    IF player^.arxWeaponowned[weapon] THEN
        P_GiveWeapon := FALSE;
        RETURN;
    END_IF
    player^.bonuscount := player^.bonuscount + GVL_DoomC.BONUSADD;
    player^.arxWeaponowned[weapon] := TRUE;
    IF GVL_Doom.deathmatch <> 0 THEN
        P_GiveAmmo(player, GVL_Doom.arWeaponinfo[weapon].ammo, 5);
    ELSE
        P_GiveAmmo(player, GVL_Doom.arWeaponinfo[weapon].ammo, 2);
    END_IF
    player^.pendingweapon := weapon;
    IF player^.nIndex = GVL_Doom.consoleplayer THEN
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_WPNUP);
    END_IF
    P_GiveWeapon := FALSE;
    RETURN;
END_IF
IF GVL_Doom.arWeaponinfo[weapon].ammo <> GVL_DoomC.AM_NOAMMO THEN
    // give one clip with a dropped weapon,
    // two clips with a found weapon
    IF xDropped THEN
        xGaveammo := P_GiveAmmo(player, GVL_Doom.arWeaponinfo[weapon].ammo, 1);
    ELSE
        xGaveammo := P_GiveAmmo(player, GVL_Doom.arWeaponinfo[weapon].ammo, 2);
    END_IF
ELSE
    xGaveammo := FALSE;
END_IF
IF player^.arxWeaponowned[weapon] THEN
    xGaveweapon := FALSE;
ELSE
    xGaveweapon := TRUE;
    player^.arxWeaponowned[weapon] := TRUE;
    player^.pendingweapon := weapon;
END_IF
P_GiveWeapon := xGaveweapon OR_ELSE xGaveammo;
''', "BOOL"),
("method", "P_GiveBody", '''// Returns false if the body isn't needed at all
METHOD P_GiveBody : BOOL
VAR_INPUT
    player : POINTER TO player_t;
    num : DINT;
END_VAR
''', '''IF player^.health >= GVL_DoomC.MAXHEALTH THEN
    P_GiveBody := FALSE;
    RETURN;
END_IF
player^.health := player^.health + num;
IF player^.health > GVL_DoomC.MAXHEALTH THEN
    player^.health := GVL_DoomC.MAXHEALTH;
END_IF
player^.mo^.health := player^.health;
P_GiveBody := TRUE;
''', "BOOL"),
("method", "P_GiveArmor", '''// Returns false if the armor is worse
// than the current armor.
METHOD P_GiveArmor : BOOL
VAR_INPUT
    player : POINTER TO player_t;
    armortype : DINT;
END_VAR
VAR
    hits : DINT;
END_VAR
''', '''hits := armortype * 100;
IF player^.armorpoints >= hits THEN
    // don't pick up
    P_GiveArmor := FALSE;
    RETURN;
END_IF
player^.armortype := armortype;
player^.armorpoints := hits;
P_GiveArmor := TRUE;
''', "BOOL"),
("method", "P_GiveCard", '''METHOD P_GiveCard
VAR_INPUT
    player : POINTER TO player_t;
    card : DINT;
END_VAR
''', '''IF player^.arxCards[card] THEN
    RETURN;
END_IF
player^.bonuscount := GVL_DoomC.BONUSADD;
player^.arxCards[card] := TRUE;
''', None),
("method", "P_GivePower", '''METHOD P_GivePower : BOOL
VAR_INPUT
    player : POINTER TO player_t;
    power : DINT;
END_VAR
''', '''IF power = GVL_DoomC.PW_INVULNERABILITY THEN
    player^.arPowers[power] := GVL_DoomC.INVULNTICS;
    P_GivePower := TRUE;
    RETURN;
END_IF
IF power = GVL_DoomC.PW_INVISIBILITY THEN
    player^.arPowers[power] := GVL_DoomC.INVISTICS;
    player^.mo^.flags := player^.mo^.flags OR GVL_DoomC.MF_SHADOW;
    P_GivePower := TRUE;
    RETURN;
END_IF
IF power = GVL_DoomC.PW_INFRARED THEN
    player^.arPowers[power] := GVL_DoomC.INFRATICS;
    P_GivePower := TRUE;
    RETURN;
END_IF
IF power = GVL_DoomC.PW_IRONFEET THEN
    player^.arPowers[power] := GVL_DoomC.IRONTICS;
    P_GivePower := TRUE;
    RETURN;
END_IF
IF power = GVL_DoomC.PW_STRENGTH THEN
    P_GiveBody(player, 100);
    player^.arPowers[power] := 1;
    P_GivePower := TRUE;
    RETURN;
END_IF
IF player^.arPowers[power] <> 0 THEN
    // already got it
    P_GivePower := FALSE;
    RETURN;
END_IF
player^.arPowers[power] := 1;
P_GivePower := TRUE;
''', "BOOL"),
("method", "P_TouchSpecialThing", '''METHOD P_TouchSpecialThing
VAR_INPUT
    special : POINTER TO mobj_t;
    toucher : POINTER TO mobj_t;
END_VAR
VAR
    sound : DINT;
    player : POINTER TO player_t;
    i : DINT;
    delta : DINT;
END_VAR
''', '''delta := special^.z - toucher^.z;
IF delta > toucher^.height OR_ELSE delta < -8 * GVL_DoomC.FRACUNIT THEN
    // out of reach
    RETURN;
END_IF
player := toucher^.player;
// Dead thing touching.
// Can happen with a sliding player corpse.
IF toucher^.health <= 0 THEN
    RETURN;
END_IF
sound := GVL_DoomC.SFX_ITEMUP;
// Identify by sprite.
CASE special^.sprite OF
    55: // SPR_ARM1
        // armor
        IF NOT P_GiveArmor(player, GVL_DoomC.DEH_GREEN_ARMOR_CLASS) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up the armor.';
    56: // SPR_ARM2
        IF NOT P_GiveArmor(player, GVL_DoomC.DEH_BLUE_ARMOR_CLASS) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up the MegaArmor!';
    60: // SPR_BON1
        // bonus items
        // can go over 100%
        player^.health := player^.health + 1;
        IF player^.health > GVL_DoomC.DEH_MAX_HEALTH THEN
            player^.health := GVL_DoomC.DEH_MAX_HEALTH;
        END_IF
        player^.mo^.health := player^.health;
        player^.message := 'Picked up a health bonus.';
    61: // SPR_BON2
        // can go over 100%
        player^.armorpoints := player^.armorpoints + 1;
        IF player^.armorpoints > GVL_DoomC.DEH_MAX_ARMOR THEN
            player^.armorpoints := GVL_DoomC.DEH_MAX_ARMOR;
        END_IF
        // DEH_GREEN_ARMOR_CLASS only applies to the green armor shirt;
        // for the armor helmets, armortype 1 is always used.
        IF player^.armortype = 0 THEN
            player^.armortype := 1;
        END_IF
        player^.message := 'Picked up an armor bonus.';
    70: // SPR_SOUL
        player^.health := player^.health + GVL_DoomC.DEH_SOULSPHERE_HEALTH;
        IF player^.health > GVL_DoomC.DEH_MAX_SOULSPHERE THEN
            player^.health := GVL_DoomC.DEH_MAX_SOULSPHERE;
        END_IF
        player^.mo^.health := player^.health;
        player^.message := 'Supercharge!';
        sound := GVL_DoomC.SFX_GETPOW;
    74: // SPR_MEGA
        IF GVL_Doom.gamemode <> GVL_DoomC.COMMERCIAL THEN
            RETURN;
        END_IF
        player^.health := GVL_DoomC.DEH_MEGASPHERE_HEALTH;
        player^.mo^.health := player^.health;
        // We always give armor type 2 for the megasphere; dehacked only
        // affects the MegaArmor.
        P_GiveArmor(player, 2);
        player^.message := 'MegaSphere!';
        sound := GVL_DoomC.SFX_GETPOW;
    62: // SPR_BKEY
        // cards
        // leave cards for everyone
        IF NOT player^.arxCards[GVL_DoomC.IT_BLUECARD] THEN
            player^.message := 'Picked up a blue keycard.';
        END_IF
        P_GiveCard(player, GVL_DoomC.IT_BLUECARD);
        IF GVL_Doom.xNetgame THEN
            RETURN;
        END_IF
    64: // SPR_YKEY
        IF NOT player^.arxCards[GVL_DoomC.IT_YELLOWCARD] THEN
            player^.message := 'Picked up a yellow keycard.';
        END_IF
        P_GiveCard(player, GVL_DoomC.IT_YELLOWCARD);
        IF GVL_Doom.xNetgame THEN
            RETURN;
        END_IF
    63: // SPR_RKEY
        IF NOT player^.arxCards[GVL_DoomC.IT_REDCARD] THEN
            player^.message := 'Picked up a red keycard.';
        END_IF
        P_GiveCard(player, GVL_DoomC.IT_REDCARD);
        IF GVL_Doom.xNetgame THEN
            RETURN;
        END_IF
    65: // SPR_BSKU
        IF NOT player^.arxCards[GVL_DoomC.IT_BLUESKULL] THEN
            player^.message := 'Picked up a blue skull key.';
        END_IF
        P_GiveCard(player, GVL_DoomC.IT_BLUESKULL);
        IF GVL_Doom.xNetgame THEN
            RETURN;
        END_IF
    67: // SPR_YSKU
        IF NOT player^.arxCards[GVL_DoomC.IT_YELLOWSKULL] THEN
            player^.message := 'Picked up a yellow skull key.';
        END_IF
        P_GiveCard(player, GVL_DoomC.IT_YELLOWSKULL);
        IF GVL_Doom.xNetgame THEN
            RETURN;
        END_IF
    66: // SPR_RSKU
        IF NOT player^.arxCards[GVL_DoomC.IT_REDSKULL] THEN
            player^.message := 'Picked up a red skull key.';
        END_IF
        P_GiveCard(player, GVL_DoomC.IT_REDSKULL);
        IF GVL_Doom.xNetgame THEN
            RETURN;
        END_IF
    68: // SPR_STIM
        // medikits, heals
        IF NOT P_GiveBody(player, 10) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up a stimpack.';
    69: // SPR_MEDI
        IF NOT P_GiveBody(player, 25) THEN
            RETURN;
        END_IF
        IF player^.health < 25 THEN
            player^.message := 'Picked up a medikit that you REALLY need!';
        ELSE
            player^.message := 'Picked up a medikit.';
        END_IF
    71: // SPR_PINV
        // power ups
        IF NOT P_GivePower(player, GVL_DoomC.PW_INVULNERABILITY) THEN
            RETURN;
        END_IF
        player^.message := 'Invulnerability!';
        sound := GVL_DoomC.SFX_GETPOW;
    72: // SPR_PSTR
        IF NOT P_GivePower(player, GVL_DoomC.PW_STRENGTH) THEN
            RETURN;
        END_IF
        player^.message := 'Berserk!';
        sound := GVL_DoomC.SFX_GETPOW;
        IF player^.readyweapon <> GVL_DoomC.WP_FIST THEN
            player^.pendingweapon := GVL_DoomC.WP_FIST;
        END_IF
    73: // SPR_PINS
        IF NOT P_GivePower(player, GVL_DoomC.PW_INVISIBILITY) THEN
            RETURN;
        END_IF
        player^.message := 'Partial Invisibility';
        sound := GVL_DoomC.SFX_GETPOW;
    75: // SPR_SUIT
        IF NOT P_GivePower(player, GVL_DoomC.PW_IRONFEET) THEN
            RETURN;
        END_IF
        player^.message := 'Radiation Shielding Suit';
        sound := GVL_DoomC.SFX_GETPOW;
    76: // SPR_PMAP
        IF NOT P_GivePower(player, GVL_DoomC.PW_ALLMAP) THEN
            RETURN;
        END_IF
        player^.message := 'Computer Area Map';
        sound := GVL_DoomC.SFX_GETPOW;
    77: // SPR_PVIS
        IF NOT P_GivePower(player, GVL_DoomC.PW_INFRARED) THEN
            RETURN;
        END_IF
        player^.message := 'Light Amplification Visor';
        sound := GVL_DoomC.SFX_GETPOW;
    78: // SPR_CLIP
        // ammo
        IF (special^.flags AND GVL_DoomC.MF_DROPPED) <> 0 THEN
            IF NOT P_GiveAmmo(player, GVL_DoomC.AM_CLIP, 0) THEN
                RETURN;
            END_IF
        ELSE
            IF NOT P_GiveAmmo(player, GVL_DoomC.AM_CLIP, 1) THEN
                RETURN;
            END_IF
        END_IF
        player^.message := 'Picked up a clip.';
    79: // SPR_AMMO
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_CLIP, 5) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up a box of bullets.';
    80: // SPR_ROCK
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_MISL, 1) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up a rocket.';
    81: // SPR_BROK
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_MISL, 5) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up a box of rockets.';
    82: // SPR_CELL
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_CELL, 1) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up an energy cell.';
    83: // SPR_CELP
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_CELL, 5) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up an energy cell pack.';
    84: // SPR_SHEL
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_SHELL, 1) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up 4 shotgun shells.';
    85: // SPR_SBOX
        IF NOT P_GiveAmmo(player, GVL_DoomC.AM_SHELL, 5) THEN
            RETURN;
        END_IF
        player^.message := 'Picked up a box of shotgun shells.';
    86: // SPR_BPAK
        IF NOT player^.xBackpack THEN
            FOR i := 0 TO GVL_DoomC.NUMAMMO - 1 DO
                player^.arMaxammo[i] := player^.arMaxammo[i] * 2;
            END_FOR
            player^.xBackpack := TRUE;
        END_IF
        FOR i := 0 TO GVL_DoomC.NUMAMMO - 1 DO
            P_GiveAmmo(player, i, 1);
        END_FOR
        player^.message := 'Picked up a backpack full of ammo!';
    87: // SPR_BFUG
        // weapons
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_BFG, FALSE) THEN
            RETURN;
        END_IF
        player^.message := 'You got the BFG9000!  Oh, yes.';
        sound := GVL_DoomC.SFX_WPNUP;
    88: // SPR_MGUN
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_CHAINGUN, (special^.flags AND GVL_DoomC.MF_DROPPED) <> 0) THEN
            RETURN;
        END_IF
        player^.message := 'You got the chaingun!';
        sound := GVL_DoomC.SFX_WPNUP;
    89: // SPR_CSAW
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_CHAINSAW, FALSE) THEN
            RETURN;
        END_IF
        player^.message := 'A chainsaw!  Find some meat!';
        sound := GVL_DoomC.SFX_WPNUP;
    90: // SPR_LAUN
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_MISSILE, FALSE) THEN
            RETURN;
        END_IF
        player^.message := 'You got the rocket launcher!';
        sound := GVL_DoomC.SFX_WPNUP;
    91: // SPR_PLAS
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_PLASMA, FALSE) THEN
            RETURN;
        END_IF
        player^.message := 'You got the plasma gun!';
        sound := GVL_DoomC.SFX_WPNUP;
    92: // SPR_SHOT
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_SHOTGUN, (special^.flags AND GVL_DoomC.MF_DROPPED) <> 0) THEN
            RETURN;
        END_IF
        player^.message := 'You got the shotgun!';
        sound := GVL_DoomC.SFX_WPNUP;
    93: // SPR_SGN2
        IF NOT P_GiveWeapon(player, GVL_DoomC.WP_SUPERSHOTGUN, (special^.flags AND GVL_DoomC.MF_DROPPED) <> 0) THEN
            RETURN;
        END_IF
        player^.message := 'You got the super shotgun!';
        sound := GVL_DoomC.SFX_WPNUP;
ELSE
    GVL_Doom.sError := 'P_SpecialThing: Unknown gettable thing';
    RETURN;
END_CASE
IF (special^.flags AND GVL_DoomC.MF_COUNTITEM) <> 0 THEN
    player^.itemcount := player^.itemcount + 1;
END_IF
GVL_Doom.fbThings.P_RemoveMobj(special);
player^.bonuscount := player^.bonuscount + GVL_DoomC.BONUSADD;
IF player^.nIndex = GVL_Doom.consoleplayer THEN
    GVL_Doom.fbSounds.S_StartSound(0, sound);
END_IF
''', None),
("method", "P_KillMobj", '''// KillMobj
METHOD P_KillMobj
VAR_INPUT
    source : POINTER TO mobj_t;
    target : POINTER TO mobj_t;
END_VAR
VAR
    item : DINT;
    mo : POINTER TO mobj_t;
END_VAR
''', '''target^.flags := target^.flags AND NOT (GVL_DoomC.MF_SHOOTABLE OR GVL_DoomC.MF_FLOAT OR GVL_DoomC.MF_SKULLFLY);
IF target^.kind <> GVL_DoomC.MT_SKULL THEN
    target^.flags := target^.flags AND NOT GVL_DoomC.MF_NOGRAVITY;
END_IF
target^.flags := target^.flags OR (GVL_DoomC.MF_CORPSE OR GVL_DoomC.MF_DROPOFF);
target^.height := DoomShr(target^.height, 2);
IF source <> 0 AND_THEN source^.player <> 0 THEN
    // count for intermission
    IF (target^.flags AND GVL_DoomC.MF_COUNTKILL) <> 0 THEN
        source^.player^.killcount := source^.player^.killcount + 1;
    END_IF
    IF target^.player <> 0 THEN
        source^.player^.arFrags[target^.player^.nIndex] := source^.player^.arFrags[target^.player^.nIndex] + 1;
    END_IF
ELSIF NOT GVL_Doom.xNetgame AND_THEN (target^.flags AND GVL_DoomC.MF_COUNTKILL) <> 0 THEN
    // count all monster deaths,
    // even those caused by other monsters
    GVL_Doom.arPlayers[0].killcount := GVL_Doom.arPlayers[0].killcount + 1;
END_IF
IF target^.player <> 0 THEN
    // count environment kills against you
    IF source = 0 THEN
        target^.player^.arFrags[target^.player^.nIndex] := target^.player^.arFrags[target^.player^.nIndex] + 1;
    END_IF
    target^.flags := target^.flags AND NOT GVL_DoomC.MF_SOLID;
    target^.player^.playerstate := GVL_DoomC.PST_DEAD;
    GVL_Doom.fbWeapons.P_DropWeapon(target^.player);
END_IF
// don't die in auto map,
// switch view prior to dying
IF target^.health < -target^.info^.spawnhealth AND_THEN target^.info^.xdeathstate <> 0 THEN
    GVL_Doom.fbThings.P_SetMobjState(target, target^.info^.xdeathstate);
ELSE
    GVL_Doom.fbThings.P_SetMobjState(target, target^.info^.deathstate);
END_IF
target^.tics := target^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3);
IF target^.tics < 1 THEN
    target^.tics := 1;
END_IF
// I_StartSound (&actor->r, actor->info->deathsound);
// In Chex Quest, monsters don't drop items.
IF GVL_Doom.gameversion = GVL_DoomC.EXE_CHEX THEN
    RETURN;
END_IF
// Drop stuff.
// This determines the kind of object spawned
// during the death frame of a thing.
CASE target^.kind OF
    23, 1: // MT_WOLFSS, MT_POSSESSED
        item := GVL_DoomC.MT_CLIP;
    2: // MT_SHOTGUY
        item := GVL_DoomC.MT_SHOTGUN;
    10: // MT_CHAINGUY
        item := GVL_DoomC.MT_CHAINGUN;
ELSE
    RETURN;
END_CASE
mo := GVL_Doom.fbThings.P_SpawnMobj(target^.x, target^.y, -2147483648, item);
// special versions of items
mo^.flags := mo^.flags OR GVL_DoomC.MF_DROPPED;
''', None),
("method", "P_DamageMobj", '''// Damages both enemies and players
// "inflictor" is the thing that caused the damage
// creature or missile, can be NULL (slime, etc)
// "source" is the thing to target after taking damage
// creature or NULL
// Source and inflictor are the same for melee attacks.
// Source can be NULL for slime, barrel explosions
// and other environmental stuff.
METHOD P_DamageMobj
VAR_INPUT
    target : POINTER TO mobj_t;
    inflictor : POINTER TO mobj_t;
    source : POINTER TO mobj_t;
    damage : DINT;
END_VAR
VAR
    ang : DWORD;
    saved : DINT;
    player : POINTER TO player_t;
    thrust : DINT;
END_VAR
''', '''IF (target^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    // shouldn't happen...
    RETURN;
END_IF
IF target^.health <= 0 THEN
    RETURN;
END_IF
IF (target^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
    target^.momz := 0;
    target^.momy := target^.momz;
    target^.momx := target^.momy;
END_IF
player := target^.player;
IF player <> 0 AND_THEN GVL_Doom.gameskill = GVL_DoomC.SK_BABY THEN
    // take half damage in trainer mode
    damage := DoomShr(damage, 1);
END_IF
// Some close combat weapons should not
// inflict thrust and push the victim out of reach,
// thus kick away unless using the chainsaw.
IF inflictor <> 0 AND_THEN (target^.flags AND GVL_DoomC.MF_NOCLIP) = 0 AND_THEN (source = 0 OR_ELSE source^.player = 0 OR_ELSE source^.player^.readyweapon <> GVL_DoomC.WP_CHAINSAW) THEN
    ang := GVL_Doom.fbGeometry.R_PointToAngle2(inflictor^.x, inflictor^.y, target^.x, target^.y);
    thrust := damage * DoomShr(GVL_DoomC.FRACUNIT, 3) * 100;
    // in 2 steps: it can be too big for 32 bits
    thrust := thrust / target^.info^.mass;
    // make fall forwards sometimes
    IF damage < 40 AND_THEN damage > target^.health AND_THEN target^.z - inflictor^.z > 64 * GVL_DoomC.FRACUNIT AND_THEN DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 1) <> 0 THEN
        ang := ang + GVL_DoomC.ANG180;
        thrust := thrust * 4;
    END_IF
    ang := SHR(ang, GVL_DoomC.ANGLETOFINESHIFT);
    target^.momx := target^.momx + DoomMul(thrust, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(ang)]);
    target^.momy := target^.momy + DoomMul(thrust, GVL_Doom.arFinesine[DWORD_TO_DINT(ang)]);
END_IF
// player specific
IF player <> 0 THEN
    // end of game hell hack
    IF INT_TO_DINT(target^.subsector^.sector^.special) = 11 AND_THEN damage >= target^.health THEN
        damage := target^.health - 1;
    END_IF
    // Below certain threshold,
    // ignore damage in GOD mode, or with INVUL power.
    IF damage < 1000 AND_THEN ((player^.cheats AND GVL_DoomC.CF_GODMODE) <> 0 OR_ELSE player^.arPowers[GVL_DoomC.PW_INVULNERABILITY] <> 0) THEN
        RETURN;
    END_IF
    IF player^.armortype <> 0 THEN
        IF player^.armortype = 1 THEN
            saved := damage / 3;
        ELSE
            saved := damage / 2;
        END_IF
        IF player^.armorpoints <= saved THEN
            // armor is used up
            saved := player^.armorpoints;
            player^.armortype := 0;
        END_IF
        player^.armorpoints := player^.armorpoints - saved;
        damage := damage - saved;
    END_IF
    // mirror mobj health here for Dave
    player^.health := player^.health - damage;
    IF player^.health < 0 THEN
        player^.health := 0;
    END_IF
    player^.attacker := source;
    // add damage after armor / invuln
    player^.damagecount := player^.damagecount + damage;
    IF player^.damagecount > 100 THEN
        // teleport stomp does 10k points...
        player^.damagecount := 100;
    END_IF
END_IF
// do the damage
target^.health := target^.health - damage;
IF target^.health <= 0 THEN
    P_KillMobj(source, target);
    RETURN;
END_IF
IF GVL_Doom.fbDice.P_Random() < target^.info^.painchance AND_THEN (target^.flags AND GVL_DoomC.MF_SKULLFLY) = 0 THEN
    // fight back!
    target^.flags := target^.flags OR GVL_DoomC.MF_JUSTHIT;
    GVL_Doom.fbThings.P_SetMobjState(target, target^.info^.painstate);
END_IF
// we're awake now...
target^.reactiontime := 0;
IF (target^.threshold = 0 OR_ELSE target^.kind = GVL_DoomC.MT_VILE) AND_THEN source <> 0 AND_THEN source <> target AND_THEN source^.kind <> GVL_DoomC.MT_VILE THEN
    // if not intent on another player,
    // chase after this one
    target^.target := source;
    target^.threshold := GVL_DoomC.BASETHRESHOLD;
    IF target^.state = ADR(GVL_Doom.arStates[target^.info^.spawnstate]) AND_THEN target^.info^.seestate <> GVL_DoomC.S_NULL THEN
        GVL_Doom.fbThings.P_SetMobjState(target, target^.info^.seestate);
    END_IF
END_IF
''', None),
("fb", "FB_DoomDice", '''// DOOM's random numbers: always the same 256 numbers in the same order,
// that is why a demo is played back exactly
FUNCTION_BLOCK FB_DoomDice
VAR
    nPlace : DINT;
END_VAR
''', '''
''', None),
("method", "P_Random", '''// ---- for the game: 0..255
METHOD P_Random : DINT
''', '''nPlace := (nPlace + 1) MOD 256;
P_Random := BYTE_TO_DINT(GVL_DoomTables.arRndtable[nPlace]);
''', "DINT"),
("method", "P_SubRandom", '''// ---- the first number minus the second one
METHOD P_SubRandom : DINT
VAR
    nFirst : DINT;
END_VAR
''', '''nFirst := P_Random();
P_SubRandom := nFirst - P_Random();
''', "DINT"),
("method", "M_ClearRandom", '''// ---- start from the beginning, also for the numbers that the display uses
METHOD M_ClearRandom
''', '''nPlace := 0;
GVL_Doom.stLink.nRandom := 0;
''', None),
("method", "Position", '''METHOD Position : DINT
''', '''Position := nPlace;
''', "DINT"),
("fb", "FB_DoomDoors", '''// Doors.
// Translated from id Software's p_doors.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomDoors
''', '''
''', None),
("method", "T_VerticalDoor", '''// VERTICAL DOORS
METHOD T_VerticalDoor
VAR_INPUT
    door : POINTER TO vldoor_t;
END_VAR
VAR
    res : DINT;
END_VAR
''', '''CASE door^.direction OF
    0:
        // WAITING
        door^.topcountdown := door^.topcountdown - 1;
        IF door^.topcountdown = 0 THEN
            CASE door^.kind OF
                5: // VLD_BLAZE_RAISE
                    // time to go back down
                    door^.direction := -1;
                    GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_BDCLS);
                0: // VLD_NORMAL
                    // time to go back down
                    door^.direction := -1;
                    GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DORCLS);
                1: // VLD_CLOSE30_THEN_OPEN
                    door^.direction := 1;
                    GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DOROPN);
            END_CASE
        END_IF
    2:
        // INITIAL WAIT
        door^.topcountdown := door^.topcountdown - 1;
        IF door^.topcountdown = 0 THEN
            CASE door^.kind OF
                4: // VLD_RAISE_IN5_MINS
                    door^.direction := 1;
                    door^.kind := GVL_DoomC.VLD_NORMAL;
                    GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DOROPN);
            END_CASE
        END_IF
    -1:
        // DOWN
        res := GVL_Doom.fbFloors.T_MovePlane(door^.sector, door^.speed, door^.sector^.floorheight, FALSE, 1, door^.direction);
        IF res = GVL_DoomC.PASTDEST THEN
            CASE door^.kind OF
                5, 7: // VLD_BLAZE_RAISE, VLD_BLAZE_CLOSE
                    door^.sector^.specialdata := 0;
                    // unlink and free
                    GVL_Doom.fbThinkers.P_RemoveThinker(ADR(door^.thinker));
                    GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_BDCLS);
                0, 2: // VLD_NORMAL, VLD_CLOSE
                    door^.sector^.specialdata := 0;
                    // unlink and free
                    GVL_Doom.fbThinkers.P_RemoveThinker(ADR(door^.thinker));
                1: // VLD_CLOSE30_THEN_OPEN
                    door^.direction := 0;
                    door^.topcountdown := GVL_DoomC.TICRATE * 30;
            END_CASE
        ELSIF res = GVL_DoomC.CRUSHED THEN
            CASE door^.kind OF
                7, 2: // VLD_BLAZE_CLOSE, VLD_CLOSE
                    ;
            ELSE
                // DO NOT GO BACK UP!
                door^.direction := 1;
                GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DOROPN);
            END_CASE
        END_IF
    1:
        // UP
        res := GVL_Doom.fbFloors.T_MovePlane(door^.sector, door^.speed, door^.topheight, FALSE, 1, door^.direction);
        IF res = GVL_DoomC.PASTDEST THEN
            CASE door^.kind OF
                5, 0: // VLD_BLAZE_RAISE, VLD_NORMAL
                    // wait at top
                    door^.direction := 0;
                    door^.topcountdown := door^.topwait;
                1, 6, 3: // VLD_CLOSE30_THEN_OPEN, VLD_BLAZE_OPEN, VLD_OPEN
                    door^.sector^.specialdata := 0;
                    // unlink and free
                    GVL_Doom.fbThinkers.P_RemoveThinker(ADR(door^.thinker));
            END_CASE
        END_IF
END_CASE
''', None),
("method", "EV_DoLockedDoor", '''// Move a locked door up/down
METHOD EV_DoLockedDoor : DINT
VAR_INPUT
    line : POINTER TO line_t;
    kind : DINT;
    thing : POINTER TO mobj_t;
END_VAR
VAR
    p : POINTER TO player_t;
END_VAR
''', '''p := thing^.player;
IF p = 0 THEN
    EV_DoLockedDoor := 0;
    RETURN;
END_IF
CASE INT_TO_DINT(line^.special) OF
    99, 133:
        // Blue Lock
        IF p = 0 THEN
            EV_DoLockedDoor := 0;
            RETURN;
        END_IF
        IF NOT p^.arxCards[GVL_DoomC.IT_BLUECARD] AND_THEN NOT p^.arxCards[GVL_DoomC.IT_BLUESKULL] THEN
            p^.message := 'You need a blue key to activate this object';
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
            EV_DoLockedDoor := 0;
            RETURN;
        END_IF
    134, 135:
        // Red Lock
        IF p = 0 THEN
            EV_DoLockedDoor := 0;
            RETURN;
        END_IF
        IF NOT p^.arxCards[GVL_DoomC.IT_REDCARD] AND_THEN NOT p^.arxCards[GVL_DoomC.IT_REDSKULL] THEN
            p^.message := 'You need a red key to activate this object';
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
            EV_DoLockedDoor := 0;
            RETURN;
        END_IF
    136, 137:
        // Yellow Lock
        IF p = 0 THEN
            EV_DoLockedDoor := 0;
            RETURN;
        END_IF
        IF NOT p^.arxCards[GVL_DoomC.IT_YELLOWCARD] AND_THEN NOT p^.arxCards[GVL_DoomC.IT_YELLOWSKULL] THEN
            p^.message := 'You need a yellow key to activate this object';
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
            EV_DoLockedDoor := 0;
            RETURN;
        END_IF
END_CASE
EV_DoLockedDoor := EV_DoDoor(line, kind);
''', "DINT"),
("method", "EV_DoDoor", '''METHOD EV_DoDoor : DINT
VAR_INPUT
    line : POINTER TO line_t;
    kind : DINT;
END_VAR
VAR
    secnum : DINT;
    rtn : DINT;
    sec : POINTER TO sector_t;
    door : POINTER TO vldoor_t;
END_VAR
''', '''secnum := -1;
rtn := 0;
WHILE TRUE DO
    secnum := GVL_Doom.fbSpecials.P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    sec := ADR(GVL_Doom.sectors[secnum]);
    IF sec^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    // new door thinker
    rtn := 1;
    GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(vldoor_t)));
    door := ADR(GVL_Doom.pTaken^);
    GVL_Doom.fbThinkers.P_AddThinker(ADR(door^.thinker));
    sec^.specialdata := ADR(door^);
    door^.thinker.func := GVL_DoomC.F_T_VERTICAL_DOOR;
    door^.sector := sec;
    door^.kind := kind;
    door^.topwait := GVL_DoomC.VDOORWAIT;
    door^.speed := GVL_DoomC.VDOORSPEED;
    CASE kind OF
        7: // VLD_BLAZE_CLOSE
            door^.topheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
            door^.topheight := door^.topheight - 4 * GVL_DoomC.FRACUNIT;
            door^.direction := -1;
            door^.speed := GVL_DoomC.VDOORSPEED * 4;
            GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_BDCLS);
        2: // VLD_CLOSE
            door^.topheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
            door^.topheight := door^.topheight - 4 * GVL_DoomC.FRACUNIT;
            door^.direction := -1;
            GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DORCLS);
        1: // VLD_CLOSE30_THEN_OPEN
            door^.topheight := sec^.ceilingheight;
            door^.direction := -1;
            GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DORCLS);
        5, 6: // VLD_BLAZE_RAISE, VLD_BLAZE_OPEN
            door^.direction := 1;
            door^.topheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
            door^.topheight := door^.topheight - 4 * GVL_DoomC.FRACUNIT;
            door^.speed := GVL_DoomC.VDOORSPEED * 4;
            IF door^.topheight <> sec^.ceilingheight THEN
                GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_BDOPN);
            END_IF
        0, 3: // VLD_NORMAL, VLD_OPEN
            door^.direction := 1;
            door^.topheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
            door^.topheight := door^.topheight - 4 * GVL_DoomC.FRACUNIT;
            IF door^.topheight <> sec^.ceilingheight THEN
                GVL_Doom.fbSounds.S_StartSound(ADR(door^.sector^.soundorg), GVL_DoomC.SFX_DOROPN);
            END_IF
    END_CASE
END_WHILE
EV_DoDoor := rtn;
''', "DINT"),
("method", "EV_VerticalDoor", '''// EV_VerticalDoor : open a door manually, no tag value
METHOD EV_VerticalDoor
VAR_INPUT
    line : POINTER TO line_t;
    thing : POINTER TO mobj_t;
END_VAR
VAR
    player : POINTER TO player_t;
    sec : POINTER TO sector_t;
    door : POINTER TO vldoor_t;
    side : DINT;
    plat : POINTER TO plat_t;
END_VAR
''', '''// only front sides can be used
side := 0;
// Check for locks
player := thing^.player;
CASE INT_TO_DINT(line^.special) OF
    26, 32:
        // Blue Lock
        IF player = 0 THEN
            RETURN;
        END_IF
        IF NOT player^.arxCards[GVL_DoomC.IT_BLUECARD] AND_THEN NOT player^.arxCards[GVL_DoomC.IT_BLUESKULL] THEN
            player^.message := 'You need a blue key to open this door';
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
            RETURN;
        END_IF
    27, 34:
        // Yellow Lock
        IF player = 0 THEN
            RETURN;
        END_IF
        IF NOT player^.arxCards[GVL_DoomC.IT_YELLOWCARD] AND_THEN NOT player^.arxCards[GVL_DoomC.IT_YELLOWSKULL] THEN
            player^.message := 'You need a yellow key to open this door';
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
            RETURN;
        END_IF
    28, 33:
        // Red Lock
        IF player = 0 THEN
            RETURN;
        END_IF
        IF NOT player^.arxCards[GVL_DoomC.IT_REDCARD] AND_THEN NOT player^.arxCards[GVL_DoomC.IT_REDSKULL] THEN
            player^.message := 'You need a red key to open this door';
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
            RETURN;
        END_IF
END_CASE
// if the sector has an active thinker, use it
sec := GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[DWORD_TO_DINT(DINT_TO_DWORD(side) XOR 1)])].sector;
IF sec^.specialdata <> 0 THEN
    door := ADR(sec^.specialdata^);
    CASE INT_TO_DINT(line^.special) OF
        1, 26, 27, 28, 117:
            IF door^.direction = -1 THEN
                // go back up
                door^.direction := 1;
            ELSE
                IF thing^.player = 0 THEN
                    // JDC: bad guys never close doors
                    RETURN;
                END_IF
                // When is a door not a door?
                // In Vanilla, door->direction is set, even though
                IF door^.thinker.func = GVL_DoomC.F_T_VERTICAL_DOOR THEN
                    // start going down immediately
                    door^.direction := -1;
                ELSIF door^.thinker.func = GVL_DoomC.F_T_PLAT_RAISE THEN
                    // Erm, this is a plat, not a door.
                    // This notably causes a problem in ep1-0500.lmp where
                    // a plat and a door are cross-referenced; the door
                    // doesn't open on 64-bit.
                    // The direction field in vldoor_t corresponds to the wait
                    // field in plat_t.  Let's set that to -1 instead.
                    plat := ADR(door^);
                    plat^.wait := -1;
                ELSE
                    // This isn't a door OR a plat.  Now we're in trouble.
                    // Try closing it anyway. At least it will work on 32-bit
                    // machines.
                    door^.direction := -1;
                END_IF
            END_IF
            RETURN;
    END_CASE
END_IF
// for proper sound
CASE INT_TO_DINT(line^.special) OF
    117, 118:
        // BLAZING DOOR RAISE
        // BLAZING DOOR OPEN
        GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_BDOPN);
ELSE
    // NORMAL DOOR SOUND
    // LOCKED DOOR SOUND
    GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_DOROPN);
END_CASE
// new door thinker
GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(vldoor_t)));
door := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(door^.thinker));
sec^.specialdata := ADR(door^);
door^.thinker.func := GVL_DoomC.F_T_VERTICAL_DOOR;
door^.sector := sec;
door^.direction := 1;
door^.speed := GVL_DoomC.VDOORSPEED;
door^.topwait := GVL_DoomC.VDOORWAIT;
CASE INT_TO_DINT(line^.special) OF
    1, 26, 27, 28:
        door^.kind := GVL_DoomC.VLD_NORMAL;
    31, 32, 33, 34:
        door^.kind := GVL_DoomC.VLD_OPEN;
        line^.special := 0;
    117:
        // blazing door raise
        door^.kind := GVL_DoomC.VLD_BLAZE_RAISE;
        door^.speed := GVL_DoomC.VDOORSPEED * 4;
    118:
        // blazing door open
        door^.kind := GVL_DoomC.VLD_BLAZE_OPEN;
        line^.special := 0;
        door^.speed := GVL_DoomC.VDOORSPEED * 4;
END_CASE
// find the top and bottom of the movement range
door^.topheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
door^.topheight := door^.topheight - 4 * GVL_DoomC.FRACUNIT;
''', None),
("method", "P_SpawnDoorCloseIn30", '''// Spawn a door that closes after 30 seconds
METHOD P_SpawnDoorCloseIn30
VAR_INPUT
    sec : POINTER TO sector_t;
END_VAR
VAR
    door : POINTER TO vldoor_t;
END_VAR
''', '''GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(vldoor_t)));
door := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(door^.thinker));
sec^.specialdata := ADR(door^);
sec^.special := 0;
door^.thinker.func := GVL_DoomC.F_T_VERTICAL_DOOR;
door^.sector := sec;
door^.direction := 0;
door^.kind := GVL_DoomC.VLD_NORMAL;
door^.speed := GVL_DoomC.VDOORSPEED;
door^.topcountdown := 30 * GVL_DoomC.TICRATE;
''', None),
("method", "P_SpawnDoorRaiseIn5Mins", '''// Spawn a door that opens after 5 minutes
METHOD P_SpawnDoorRaiseIn5Mins
VAR_INPUT
    sec : POINTER TO sector_t;
    secnum : DINT;
END_VAR
VAR
    door : POINTER TO vldoor_t;
END_VAR
''', '''GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(vldoor_t)));
door := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(door^.thinker));
sec^.specialdata := ADR(door^);
sec^.special := 0;
door^.thinker.func := GVL_DoomC.F_T_VERTICAL_DOOR;
door^.sector := sec;
door^.direction := 2;
door^.kind := GVL_DoomC.VLD_RAISE_IN5_MINS;
door^.speed := GVL_DoomC.VDOORSPEED;
door^.topheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
door^.topheight := door^.topheight - 4 * GVL_DoomC.FRACUNIT;
door^.topwait := GVL_DoomC.VDOORWAIT;
door^.topcountdown := 300 * GVL_DoomC.TICRATE;
''', None),
("fb", "FB_DoomDraw", '''// Pictures and texts on the screen. A picture in the WAD is a "patch": columns
// of pixels with holes in between.
FUNCTION_BLOCK FB_DoomDraw
VAR_INPUT
    pScreen : POINTER TO BYTE; // where to draw, 320 x 200
END_VAR
VAR_OUTPUT
    xReady : BOOL;
END_VAR
VAR
    pLink : POINTER TO ST_DoomLink;
    pWad : POINTER TO BYTE;
    arnTable : ARRAY[0..32767] OF DINT; // finds a lump by name: number + 1, 0 = free
    arnFont : ARRAY[0..63] OF DINT; // positions of the letters ! to _
    arKey : ARRAY[0..7] OF BYTE;
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once: make the table of names
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
END_VAR
VAR
    n : DINT;
    nAt : DINT;
END_VAR
''', '''pLink := pShared;
pWad := pLink^.pWad;
FOR n := 0 TO 32767 DO
    arnTable[n] := 0;
END_FOR
FOR n := MIN(pLink^.nLumps, 30000) - 1 TO 0 BY -1 DO
    nAt := Place(ADR(pWad[pLink^.nLumpTable + n * 16 + 8]));
    IF arnTable[nAt] = 0 THEN // the last one with this name wins
        arnTable[nAt] := n + 1;
    END_IF
END_FOR
FOR n := 0 TO 62 DO
    arnFont[n] := Numbered('STCFN000', n + 33);
END_FOR
xReady := TRUE;
''', None),
("method", "Place", '''// ---- the place of a name in the table, or the free place where it belongs
METHOD PRIVATE Place : DINT
VAR_INPUT
    pName : POINTER TO BYTE; // up to 8 letters, ends with 0 when shorter
END_VAR
VAR
    i : DINT;
    nAt : DINT;
    dwSum : DWORD;
    byLetter : BYTE;
    xEnd : BOOL;
    xSame : BOOL;
    pEntry : POINTER TO BYTE;
END_VAR
''', '''dwSum := 0;
FOR i := 0 TO 7 DO
    byLetter := 0;
    IF NOT xEnd THEN
        byLetter := pName[i];
        xEnd := byLetter = 0;
    END_IF
    IF (byLetter >= 97) AND (byLetter <= 122) THEN
        byLetter := byLetter - 32;
    END_IF
    arKey[i] := byLetter;
    dwSum := dwSum * 37;
    dwSum := dwSum + BYTE_TO_DWORD(byLetter);
END_FOR
nAt := DWORD_TO_DINT((dwSum XOR SHR(dwSum, 15)) AND 32767);
WHILE arnTable[nAt] <> 0 DO
    pEntry := ADR(pWad[pLink^.nLumpTable + (arnTable[nAt] - 1) * 16 + 8]);
    FOR i := 0 TO 7 DO
        byLetter := pEntry[i];
        IF (byLetter >= 97) AND (byLetter <= 122) THEN
            byLetter := byLetter - 32;
        END_IF
        xSame := byLetter = arKey[i];
        IF (byLetter = 0) OR NOT xSame THEN
            EXIT;
        END_IF
    END_FOR
    IF xSame THEN
        EXIT;
    END_IF
    nAt := (nAt + 1) MOD 32768;
END_WHILE
Place := nAt;
''', "DINT"),
("method", "Number", '''// ---- number of a lump, -1 = not there
METHOD Number : DINT
VAR_INPUT
    pName : POINTER TO BYTE;
END_VAR
''', '''Number := arnTable[Place(pName)] - 1;
''', "DINT"),
("method", "Position", '''// ---- where lump n starts in the WAD, -1 = not there
METHOD Position : DINT
VAR_INPUT
    n : DINT;
END_VAR
VAR
    pNumber : POINTER TO DINT;
END_VAR
''', '''Position := -1;
IF (n >= 0) AND (n < pLink^.nLumps) THEN
    pNumber := ADR(pWad[pLink^.nLumpTable + n * 16]);
    Position := pNumber^;
END_IF
''', "DINT"),
("method", "Lump", '''// ---- where a lump with this name starts
METHOD Lump : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
''', '''Lump := Position(Number(ADR(sName)));
''', "DINT"),
("method", "Numbered", '''// ---- the same with a number at the end: 'WINUM0' and 7 gives WINUM7
METHOD Numbered : DINT
VAR_INPUT
    sName : STRING(8);
    nNumber : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''WHILE (i < 8) AND (sName[i] <> 0) DO
    i := i + 1;
END_WHILE
i := i - 1;
WHILE (nNumber > 0) AND (i >= 0) DO
    sName[i] := DINT_TO_BYTE(48 + nNumber MOD 10);
    nNumber := nNumber / 10;
    i := i - 1;
END_WHILE
Numbered := Position(Number(ADR(sName)));
''', "DINT"),
("method", "Size", '''// ---- size and offsets of a patch: 0 = width, 1 = height, 2 = left, 3 = top
METHOD Size : DINT
VAR_INPUT
    nPatch : DINT;
    nWhich : DINT;
END_VAR
VAR
    pHead : POINTER TO INT;
END_VAR
''', '''Size := 0;
IF nPatch >= 0 THEN
    pHead := ADR(pWad[nPatch]);
    Size := INT_TO_DINT(pHead[nWhich]);
END_IF
''', "DINT"),
("method", "Patch", '''// ---- draw a patch
METHOD Patch
VAR_INPUT
    nPatch : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
VAR
    c : DINT;
    nWidth : DINT;
END_VAR
''', '''nWidth := Size(nPatch, 0);
nX := nX - Size(nPatch, 2);
nY := nY - Size(nPatch, 3);
FOR c := 0 TO nWidth - 1 DO
    Column(nPatch, c, nX + c, nY);
END_FOR
''', None),
("method", "PatchMirrored", '''// ---- draw a patch, left and right changed
METHOD PatchMirrored
VAR_INPUT
    nPatch : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
VAR
    c : DINT;
    nWidth : DINT;
END_VAR
''', '''nWidth := Size(nPatch, 0);
nX := nX - Size(nPatch, 2);
nY := nY - Size(nPatch, 3);
FOR c := 0 TO nWidth - 1 DO
    Column(nPatch, nWidth - 1 - c, nX + c, nY);
END_FOR
''', None),
("method", "Column", '''// ---- draw one column of a patch
METHOD Column
VAR_INPUT
    nPatch : DINT;
    nColumn : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
VAR
    pOffset : POINTER TO DINT;
    pPost : POINTER TO BYTE;
    pTo : POINTER TO BYTE;
    nCount : DINT;
    nRow : DINT;
    i : DINT;
END_VAR
''', '''IF (nPatch < 0) OR (nX < 0) OR (nX > 319) THEN
    RETURN;
END_IF
pOffset := ADR(pWad[nPatch + 8]);
pPost := ADR(pWad[nPatch + pOffset[nColumn]]);
WHILE pPost[0] <> 255 DO
    nCount := BYTE_TO_DINT(pPost[1]);
    nRow := nY + BYTE_TO_DINT(pPost[0]);
    pTo := ADR(pScreen[nRow * 320 + nX]);
    IF (nRow >= 0) AND (nRow + nCount <= 200) THEN
        FOR i := 3 TO nCount + 2 DO
            pTo[0] := pPost[i];
            pTo := pTo + 320;
        END_FOR
    ELSE
        FOR i := 3 TO nCount + 2 DO
            IF (nRow >= 0) AND (nRow < 200) THEN
                pTo[0] := pPost[i];
            END_IF
            nRow := nRow + 1;
            pTo := pTo + 320;
        END_FOR
    END_IF
    pPost := ADR(pPost[nCount + 4]);
END_WHILE
''', None),
("method", "Letter", '''// ---- the patch of a letter, -1 = none
METHOD PRIVATE Letter : DINT
VAR_INPUT
    byLetter : BYTE;
END_VAR
''', '''IF (byLetter >= 97) AND (byLetter <= 122) THEN
    byLetter := byLetter - 32; // the font has only capitals
END_IF
Letter := -1;
IF (byLetter >= 33) AND (byLetter <= 95) THEN
    Letter := arnFont[BYTE_TO_DINT(byLetter) - 33];
END_IF
''', "DINT"),
("method", "LineHeight", '''// ---- height of a line of text
METHOD LineHeight : DINT
''', '''LineHeight := Size(arnFont[0], 1);
''', "DINT"),
("method", "Width", '''// ---- width of a text in pixels
METHOD Width : DINT
VAR_INPUT
    pText : POINTER TO BYTE;
END_VAR
VAR
    i : DINT;
    n : DINT;
    nPatch : DINT;
END_VAR
''', '''n := 0;
WHILE pText[i] <> 0 DO
    nPatch := Letter(pText[i]);
    IF nPatch < 0 THEN
        n := n + 4;
    ELSE
        n := n + Size(nPatch, 0);
    END_IF
    i := i + 1;
END_WHILE
Width := n;
''', "DINT"),
("method", "Text", '''// ---- draw a text, at most nMax letters
METHOD Text
VAR_INPUT
    pText : POINTER TO BYTE; // ends with 0, 10 = next line
    nX : DINT;
    nY : DINT;
    nLine : DINT; // pixels from line to line
    nMax : DINT;
END_VAR
VAR
    i : DINT;
    x : DINT;
    nPatch : DINT;
END_VAR
''', '''x := nX;
WHILE (pText[i] <> 0) AND (i < nMax) DO
    IF pText[i] = 10 THEN
        x := nX;
        nY := nY + nLine;
    ELSE
        nPatch := Letter(pText[i]);
        IF nPatch < 0 THEN
            x := x + 4;
        ELSIF x + Size(nPatch, 0) > 320 THEN
            EXIT;
        ELSE
            Patch(nPatch, x, nY);
            x := x + Size(nPatch, 0);
        END_IF
    END_IF
    i := i + 1;
END_WHILE
''', None),
("method", "Tiles", '''// ---- fill the screen with a floor picture of 64 x 64
METHOD Tiles
VAR_INPUT
    nFlat : DINT;
    nRows : DINT;
END_VAR
VAR
    x : DINT;
    y : DINT;
    pFrom : POINTER TO LWORD;
    pTo : POINTER TO LWORD;
END_VAR
''', '''IF nFlat < 0 THEN
    RETURN;
END_IF
pTo := ADR(pScreen^);
FOR y := 0 TO nRows - 1 DO
    pFrom := ADR(pWad[nFlat + y MOD 64 * 64]);
    FOR x := 0 TO 39 DO
        pTo[x] := pFrom[x MOD 8];
    END_FOR
    pTo := pTo + 320;
END_FOR
''', None),
("fb", "FB_DoomEnding", '''// The end of the game: the story, the last picture and the monsters of DOOM 2.
// Translated from id Software's f_finale.c (GPL version 2).
FUNCTION_BLOCK FB_DoomEnding
VAR
    pLink : POINTER TO ST_DoomLink;
    pDraw : POINTER TO FB_DoomDraw;
    pRender : POINTER TO FB_DoomRender;
    nLastStage : DINT; // how many letters of "The End" were shot
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
    pDrawer : POINTER TO FB_DoomDraw;
    pRenderer : POINTER TO FB_DoomRender;
END_VAR
''', '''pLink := pShared;
pDraw := pDrawer;
pRender := pRenderer;
''', None),
("method", "Draw", '''METHOD Draw
VAR
    n : DINT;
END_VAR
''', '''CASE pLink^.nEndStage OF
    0: // the story, letter by letter
        pDraw^.Tiles(pDraw^.Position(pDraw^.Number(ADR(pLink^.arEndFlat))), 200);
        pDraw^.Text(pLink^.pEndText, 10, 10, 11, MAX(pLink^.nEndCount - 10, 0) / 3);
    1:
        DrawLast();
    2:
        pDraw^.Patch(pDraw^.Lump('BOSSBACK'), 0, 0);
        pDraw^.Text(pLink^.pEndText, 160 - pDraw^.Width(pLink^.pEndText) / 2, 180, 0, 80);
        n := pRender^.SpritePatch(pLink^.nCastSprite, pLink^.nCastFrame);
        IF pRender^.SpriteMirrored(pLink^.nCastSprite, pLink^.nCastFrame) THEN
            pDraw^.PatchMirrored(n, 160, 170);
        ELSE
            pDraw^.Patch(n, 160, 170);
        END_IF
END_CASE
''', None),
("method", "DrawLast", '''// ---- the last picture of every episode
METHOD PRIVATE DrawLast
''', '''CASE pLink^.nEpisode OF
    1:
        IF pLink^.nMode = 3 THEN
            pDraw^.Patch(pDraw^.Lump('CREDIT'), 0, 0);
        ELSE
            pDraw^.Patch(pDraw^.Lump('HELP2'), 0, 0);
        END_IF
    2:
        pDraw^.Patch(pDraw^.Lump('VICTORY2'), 0, 0);
    3:
        Scroll();
    4:
        pDraw^.Patch(pDraw^.Lump('ENDPIC'), 0, 0);
END_CASE
''', None),
("method", "Scroll", '''// ---- the end of episode 3 is twice as wide as the screen
METHOD PRIVATE Scroll
VAR
    x : DINT;
    nFrom : DINT;
    nLeft : DINT;
    nRight : DINT;
    nStage : DINT;
END_VAR
''', '''nLeft := pDraw^.Lump('PFUB2');
nRight := pDraw^.Lump('PFUB1');
nFrom := LIMIT(0, 320 - (pLink^.nEndCount - 230) / 2, 320);
FOR x := 0 TO 319 DO
    IF x + nFrom < 320 THEN
        pDraw^.Column(nLeft, x + nFrom, x, 0);
    ELSE
        pDraw^.Column(nRight, x + nFrom - 320, x, 0);
    END_IF
END_FOR
IF pLink^.nEndCount >= 1130 THEN
    nStage := LIMIT(0, (pLink^.nEndCount - 1180) / 5, 6);
    IF nStage > nLastStage THEN
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PISTOL);
    END_IF
    nLastStage := nStage;
    pDraw^.Patch(pDraw^.Numbered('END0', nStage), 108, 68);
END_IF
''', None),
("fb", "FB_DoomEnemies", '''// What the monsters do.
// Translated from id Software's p_enemy.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomEnemies
VAR
    A_BrainSpit_easy : DINT;
END_VAR
''', '''
''', None),
("method", "P_NoiseAlert", '''// If a monster yells at a player,
// it will alert other monsters to the player.
METHOD P_NoiseAlert
VAR_INPUT
    target : POINTER TO mobj_t;
    emmiter : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.soundtarget := target;
GVL_Doom.validcount := GVL_Doom.validcount + 1;
P_RecursiveSound(emmiter^.subsector^.sector, 0);
''', None),
("method", "P_CheckMeleeRange", '''METHOD P_CheckMeleeRange : BOOL
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    pl : POINTER TO mobj_t;
    dist : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    P_CheckMeleeRange := FALSE;
    RETURN;
END_IF
pl := actor^.target;
dist := GVL_Doom.fbGeometry.P_AproxDistance(pl^.x - actor^.x, pl^.y - actor^.y);
IF dist >= GVL_DoomC.MELEERANGE - 20 * GVL_DoomC.FRACUNIT + pl^.info^.radius THEN
    P_CheckMeleeRange := FALSE;
    RETURN;
END_IF
IF NOT GVL_Doom.fbSight.P_CheckSight(actor, actor^.target) THEN
    P_CheckMeleeRange := FALSE;
    RETURN;
END_IF
P_CheckMeleeRange := TRUE;
''', "BOOL"),
("method", "P_CheckMissileRange", '''METHOD P_CheckMissileRange : BOOL
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    dist : DINT;
END_VAR
''', '''IF NOT GVL_Doom.fbSight.P_CheckSight(actor, actor^.target) THEN
    P_CheckMissileRange := FALSE;
    RETURN;
END_IF
IF (actor^.flags AND GVL_DoomC.MF_JUSTHIT) <> 0 THEN
    // the target just hit the enemy,
    // so fight back!
    actor^.flags := actor^.flags AND NOT GVL_DoomC.MF_JUSTHIT;
    P_CheckMissileRange := TRUE;
    RETURN;
END_IF
IF actor^.reactiontime <> 0 THEN
    // do not attack yet
    P_CheckMissileRange := FALSE;
    RETURN;
END_IF
// OPTIMIZE: get this from a global checksight
dist := GVL_Doom.fbGeometry.P_AproxDistance(actor^.x - actor^.target^.x, actor^.y - actor^.target^.y) - 64 * GVL_DoomC.FRACUNIT;
IF actor^.info^.meleestate = 0 THEN
    // no melee attack, so fire more
    dist := dist - 128 * GVL_DoomC.FRACUNIT;
END_IF
dist := DoomShr(dist, 16);
IF actor^.kind = GVL_DoomC.MT_VILE THEN
    IF dist > 896 THEN
        // too far away
        P_CheckMissileRange := FALSE;
        RETURN;
    END_IF
END_IF
IF actor^.kind = GVL_DoomC.MT_UNDEAD THEN
    IF dist < 196 THEN
        // close for fist attack
        P_CheckMissileRange := FALSE;
        RETURN;
    END_IF
    dist := DoomShr(dist, 1);
END_IF
IF actor^.kind = GVL_DoomC.MT_CYBORG OR_ELSE actor^.kind = GVL_DoomC.MT_SPIDER OR_ELSE actor^.kind = GVL_DoomC.MT_SKULL THEN
    dist := DoomShr(dist, 1);
END_IF
IF dist > 200 THEN
    dist := 200;
END_IF
IF actor^.kind = GVL_DoomC.MT_CYBORG AND_THEN dist > 160 THEN
    dist := 160;
END_IF
IF GVL_Doom.fbDice.P_Random() < dist THEN
    P_CheckMissileRange := FALSE;
    RETURN;
END_IF
P_CheckMissileRange := TRUE;
''', "BOOL"),
("method", "P_Move", '''METHOD P_Move : BOOL
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    tryx : DINT;
    tryy : DINT;
    ld1 : POINTER TO line_t;
    xTry_ok : BOOL;
    xGood : BOOL;
    nT1 : DINT;
END_VAR
''', '''// warning: 'catch', 'throw', and 'try'
// are all C++ reserved words
IF actor^.movedir = GVL_DoomC.DI_NODIR THEN
    P_Move := FALSE;
    RETURN;
END_IF
IF actor^.movedir > 8 THEN
    GVL_Doom.sError := 'Weird actor->movedir!';
    RETURN;
END_IF
tryx := actor^.x + actor^.info^.speed * GVL_Doom.arXspeed[actor^.movedir];
tryy := actor^.y + actor^.info^.speed * GVL_Doom.arYspeed[actor^.movedir];
xTry_ok := GVL_Doom.fbMoves.P_TryMove(actor, tryx, tryy);
IF NOT xTry_ok THEN
    // open any specials
    IF (actor^.flags AND GVL_DoomC.MF_FLOAT) <> 0 AND_THEN GVL_Doom.xFloatok THEN
        // must adjust height
        IF actor^.z < GVL_Doom.tmfloorz THEN
            actor^.z := actor^.z + GVL_DoomC.FLOATSPEED;
        ELSE
            actor^.z := actor^.z - GVL_DoomC.FLOATSPEED;
        END_IF
        actor^.flags := actor^.flags OR GVL_DoomC.MF_INFLOAT;
        P_Move := TRUE;
        RETURN;
    END_IF
    IF GVL_Doom.numspechit = 0 THEN
        P_Move := FALSE;
        RETURN;
    END_IF
    actor^.movedir := GVL_DoomC.DI_NODIR;
    xGood := FALSE;
    WHILE TRUE DO
        nT1 := GVL_Doom.numspechit;
        GVL_Doom.numspechit := GVL_Doom.numspechit - 1;
        IF NOT (nT1 <> 0) THEN
            EXIT;
        END_IF
        ld1 := GVL_Doom.arSpechit[GVL_Doom.numspechit];
        // if the special is not a door
        // that can be opened,
        // return false
        IF GVL_Doom.fbSwitches.P_UseSpecialLine(actor, ld1, 0) THEN
            xGood := TRUE;
        END_IF
    END_WHILE
    P_Move := xGood;
    RETURN;
ELSE
    actor^.flags := actor^.flags AND NOT GVL_DoomC.MF_INFLOAT;
END_IF
IF (actor^.flags AND GVL_DoomC.MF_FLOAT) = 0 THEN
    actor^.z := actor^.floorz;
END_IF
P_Move := TRUE;
''', "BOOL"),
("method", "P_TryWalk", '''// TryWalk
// Attempts to move actor on
// in its current (ob->moveangle) direction.
// If blocked by either a wall or an actor
// returns FALSE
// If move is either clear or blocked only by a door,
// returns TRUE and sets...
// If a door is in the way,
// an OpenDoor call is made to start it opening.
METHOD P_TryWalk : BOOL
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF NOT P_Move(actor) THEN
    P_TryWalk := FALSE;
    RETURN;
END_IF
actor^.movecount := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 16#F);
P_TryWalk := TRUE;
''', "BOOL"),
("method", "P_NewChaseDir", '''METHOD P_NewChaseDir
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    deltax : DINT;
    deltay : DINT;
    arD : ARRAY[0..2] OF DINT;
    tdir : DINT;
    olddir : DINT;
    turnaround : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    GVL_Doom.sError := 'P_NewChaseDir: called with no target';
    RETURN;
END_IF
olddir := actor^.movedir;
turnaround := GVL_Doom.arOpposite[olddir];
deltax := actor^.target^.x - actor^.x;
deltay := actor^.target^.y - actor^.y;
IF deltax > 10 * GVL_DoomC.FRACUNIT THEN
    arD[1] := GVL_DoomC.DI_EAST;
ELSIF deltax < -10 * GVL_DoomC.FRACUNIT THEN
    arD[1] := GVL_DoomC.DI_WEST;
ELSE
    arD[1] := GVL_DoomC.DI_NODIR;
END_IF
IF deltay < -10 * GVL_DoomC.FRACUNIT THEN
    arD[2] := GVL_DoomC.DI_SOUTH;
ELSIF deltay > 10 * GVL_DoomC.FRACUNIT THEN
    arD[2] := GVL_DoomC.DI_NORTH;
ELSE
    arD[2] := GVL_DoomC.DI_NODIR;
END_IF
// try direct route
IF arD[1] <> GVL_DoomC.DI_NODIR AND_THEN arD[2] <> GVL_DoomC.DI_NODIR THEN
    actor^.movedir := GVL_Doom.arDiags[BOOL_TO_DINT(deltay < 0) * 2 + BOOL_TO_DINT(deltax > 0)];
    IF actor^.movedir <> turnaround AND_THEN P_TryWalk(actor) THEN
        RETURN;
    END_IF
END_IF
// try other directions
IF GVL_Doom.fbDice.P_Random() > 200 OR_ELSE ABS(deltay) > ABS(deltax) THEN
    tdir := arD[1];
    arD[1] := arD[2];
    arD[2] := tdir;
END_IF
IF arD[1] = turnaround THEN
    arD[1] := GVL_DoomC.DI_NODIR;
END_IF
IF arD[2] = turnaround THEN
    arD[2] := GVL_DoomC.DI_NODIR;
END_IF
IF arD[1] <> GVL_DoomC.DI_NODIR THEN
    actor^.movedir := arD[1];
    IF P_TryWalk(actor) THEN
        // either moved forward or attacked
        RETURN;
    END_IF
END_IF
IF arD[2] <> GVL_DoomC.DI_NODIR THEN
    actor^.movedir := arD[2];
    IF P_TryWalk(actor) THEN
        RETURN;
    END_IF
END_IF
// there is no direct path to the player,
// so pick another direction.
IF olddir <> GVL_DoomC.DI_NODIR THEN
    actor^.movedir := olddir;
    IF P_TryWalk(actor) THEN
        RETURN;
    END_IF
END_IF
// randomly determine direction of search
IF DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 1) <> 0 THEN
    FOR tdir := GVL_DoomC.DI_EAST TO GVL_DoomC.DI_SOUTHEAST DO
        IF tdir <> turnaround THEN
            actor^.movedir := tdir;
            IF P_TryWalk(actor) THEN
                RETURN;
            END_IF
        END_IF
    END_FOR
ELSE
    tdir := GVL_DoomC.DI_SOUTHEAST;
    WHILE tdir <> GVL_DoomC.DI_EAST - 1 DO
        IF tdir <> turnaround THEN
            actor^.movedir := tdir;
            IF P_TryWalk(actor) THEN
                RETURN;
            END_IF
        END_IF
        tdir := tdir - 1;
    END_WHILE
END_IF
IF turnaround <> GVL_DoomC.DI_NODIR THEN
    actor^.movedir := turnaround;
    IF P_TryWalk(actor) THEN
        RETURN;
    END_IF
END_IF
// can not move
actor^.movedir := GVL_DoomC.DI_NODIR;
''', None),
("method", "P_LookForPlayers", '''// If allaround is false, only look 180 degrees in front.
// Returns true if a player is targeted.
METHOD P_LookForPlayers : BOOL
VAR_INPUT
    actor : POINTER TO mobj_t;
    xAllaround : BOOL;
END_VAR
VAR
    c : DINT;
    stop : DINT;
    player : POINTER TO player_t;
    an : DWORD;
    dist : DINT;
    nT1 : DINT;
END_VAR
''', '''c := 0;
stop := DWORD_TO_DINT(DINT_TO_DWORD(actor^.lastlook - 1) AND 3);
WHILE TRUE DO
    IF NOT GVL_Doom.arxPlayeringame[actor^.lastlook] THEN
        actor^.lastlook := DWORD_TO_DINT(DINT_TO_DWORD(actor^.lastlook + 1) AND 3);
        CONTINUE;
    END_IF
    nT1 := c;
    c := c + 1;
    IF nT1 = 2 OR_ELSE actor^.lastlook = stop THEN
        // done looking
        P_LookForPlayers := FALSE;
        RETURN;
    END_IF
    player := ADR(GVL_Doom.arPlayers[actor^.lastlook]);
    IF player^.health <= 0 THEN
        // dead
        actor^.lastlook := DWORD_TO_DINT(DINT_TO_DWORD(actor^.lastlook + 1) AND 3);
        CONTINUE;
    END_IF
    IF NOT GVL_Doom.fbSight.P_CheckSight(actor, player^.mo) THEN
        // out of sight
        actor^.lastlook := DWORD_TO_DINT(DINT_TO_DWORD(actor^.lastlook + 1) AND 3);
        CONTINUE;
    END_IF
    IF NOT xAllaround THEN
        an := GVL_Doom.fbGeometry.R_PointToAngle2(actor^.x, actor^.y, player^.mo^.x, player^.mo^.y) - actor^.angle;
        IF an > GVL_DoomC.ANG90 AND_THEN an < GVL_DoomC.ANG270 THEN
            dist := GVL_Doom.fbGeometry.P_AproxDistance(player^.mo^.x - actor^.x, player^.mo^.y - actor^.y);
            // if real close, react anyway
            IF dist > GVL_DoomC.MELEERANGE THEN
                // behind back
                actor^.lastlook := DWORD_TO_DINT(DINT_TO_DWORD(actor^.lastlook + 1) AND 3);
                CONTINUE;
            END_IF
        END_IF
    END_IF
    actor^.target := player^.mo;
    P_LookForPlayers := TRUE;
    RETURN;
    actor^.lastlook := DWORD_TO_DINT(DINT_TO_DWORD(actor^.lastlook + 1) AND 3);
END_WHILE
P_LookForPlayers := FALSE;
''', "BOOL"),
("method", "A_KeenDie", '''// DOOM II special, map 32.
// Uses special tag 666.
METHOD A_KeenDie
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    th : POINTER TO thinker_t;
    mo2 : POINTER TO mobj_t;
    junk : line_t;
END_VAR
''', '''A_Fall(mo);
// scan the remaining thinkers
// to see if all Keens are dead
th := GVL_Doom.thinkercap.next;
WHILE th <> ADR(GVL_Doom.thinkercap) DO
    IF th^.func <> GVL_DoomC.F_P_MOBJ_THINKER THEN
        th := th^.next;
        CONTINUE;
    END_IF
    mo2 := ADR(th^);
    IF mo2 <> mo AND_THEN mo2^.kind = mo^.kind AND_THEN mo2^.health > 0 THEN
        // other Keen not dead
        RETURN;
    END_IF
    th := th^.next;
END_WHILE
junk.tag := 666;
GVL_Doom.fbDoors.EV_DoDoor(ADR(junk), GVL_DoomC.VLD_OPEN);
''', None),
("method", "A_FaceTarget", '''METHOD A_FaceTarget
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
actor^.flags := actor^.flags AND NOT GVL_DoomC.MF_AMBUSH;
actor^.angle := GVL_Doom.fbGeometry.R_PointToAngle2(actor^.x, actor^.y, actor^.target^.x, actor^.target^.y);
IF (actor^.target^.flags AND GVL_DoomC.MF_SHADOW) <> 0 THEN
    actor^.angle := actor^.angle + DINT_TO_DWORD(GVL_Doom.fbDice.P_SubRandom() * 2097152);
END_IF
''', None),
("method", "A_PosAttack", '''METHOD A_PosAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    angle : DINT;
    damage : DINT;
    slope : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
angle := DWORD_TO_DINT(actor^.angle);
slope := GVL_Doom.fbMoves.P_AimLineAttack(actor, DINT_TO_DWORD(angle), GVL_DoomC.MISSILERANGE);
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_PISTOL);
angle := angle + GVL_Doom.fbDice.P_SubRandom() * 1048576;
damage := (GVL_Doom.fbDice.P_Random() MOD 5 + 1) * 3;
GVL_Doom.fbMoves.P_LineAttack(actor, DINT_TO_DWORD(angle), GVL_DoomC.MISSILERANGE, slope, damage);
''', None),
("method", "A_SPosAttack", '''METHOD A_SPosAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    i : DINT;
    angle : DINT;
    bangle : DINT;
    damage : DINT;
    slope : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_SHOTGN);
bangle := DWORD_TO_DINT(actor^.angle);
slope := GVL_Doom.fbMoves.P_AimLineAttack(actor, DINT_TO_DWORD(bangle), GVL_DoomC.MISSILERANGE);
FOR i := 0 TO 2 DO
    angle := bangle + GVL_Doom.fbDice.P_SubRandom() * 1048576;
    damage := (GVL_Doom.fbDice.P_Random() MOD 5 + 1) * 3;
    GVL_Doom.fbMoves.P_LineAttack(actor, DINT_TO_DWORD(angle), GVL_DoomC.MISSILERANGE, slope, damage);
END_FOR
''', None),
("method", "A_CPosAttack", '''METHOD A_CPosAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    angle : DINT;
    bangle : DINT;
    damage : DINT;
    slope : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_SHOTGN);
bangle := DWORD_TO_DINT(actor^.angle);
slope := GVL_Doom.fbMoves.P_AimLineAttack(actor, DINT_TO_DWORD(bangle), GVL_DoomC.MISSILERANGE);
angle := bangle + GVL_Doom.fbDice.P_SubRandom() * 1048576;
damage := (GVL_Doom.fbDice.P_Random() MOD 5 + 1) * 3;
GVL_Doom.fbMoves.P_LineAttack(actor, DINT_TO_DWORD(angle), GVL_DoomC.MISSILERANGE, slope, damage);
''', None),
("method", "A_CPosRefire", '''METHOD A_CPosRefire
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''// keep firing unless target got out of sight
A_FaceTarget(actor);
IF GVL_Doom.fbDice.P_Random() < 40 THEN
    RETURN;
END_IF
IF actor^.target = 0 OR_ELSE actor^.target^.health <= 0 OR_ELSE NOT GVL_Doom.fbSight.P_CheckSight(actor, actor^.target) THEN
    GVL_Doom.fbThings.P_SetMobjState(actor, actor^.info^.seestate);
END_IF
''', None),
("method", "A_SpidRefire", '''METHOD A_SpidRefire
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''// keep firing unless target got out of sight
A_FaceTarget(actor);
IF GVL_Doom.fbDice.P_Random() < 10 THEN
    RETURN;
END_IF
IF actor^.target = 0 OR_ELSE actor^.target^.health <= 0 OR_ELSE NOT GVL_Doom.fbSight.P_CheckSight(actor, actor^.target) THEN
    GVL_Doom.fbThings.P_SetMobjState(actor, actor^.info^.seestate);
END_IF
''', None),
("method", "A_BspiAttack", '''METHOD A_BspiAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
// launch a missile
GVL_Doom.fbThings.P_SpawnMissile(actor, actor^.target, GVL_DoomC.MT_ARACHPLAZ);
''', None),
("method", "A_TroopAttack", '''METHOD A_TroopAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    damage : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
IF P_CheckMeleeRange(actor) THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_CLAW);
    damage := (GVL_Doom.fbDice.P_Random() MOD 8 + 1) * 3;
    GVL_Doom.fbDamage.P_DamageMobj(actor^.target, actor, actor, damage);
    RETURN;
END_IF
// launch a missile
GVL_Doom.fbThings.P_SpawnMissile(actor, actor^.target, GVL_DoomC.MT_TROOPSHOT);
''', None),
("method", "A_SargAttack", '''METHOD A_SargAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    damage : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
IF P_CheckMeleeRange(actor) THEN
    damage := (GVL_Doom.fbDice.P_Random() MOD 10 + 1) * 4;
    GVL_Doom.fbDamage.P_DamageMobj(actor^.target, actor, actor, damage);
END_IF
''', None),
("method", "A_HeadAttack", '''METHOD A_HeadAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    damage : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
IF P_CheckMeleeRange(actor) THEN
    damage := (GVL_Doom.fbDice.P_Random() MOD 6 + 1) * 10;
    GVL_Doom.fbDamage.P_DamageMobj(actor^.target, actor, actor, damage);
    RETURN;
END_IF
// launch a missile
GVL_Doom.fbThings.P_SpawnMissile(actor, actor^.target, GVL_DoomC.MT_HEADSHOT);
''', None),
("method", "A_CyberAttack", '''METHOD A_CyberAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
GVL_Doom.fbThings.P_SpawnMissile(actor, actor^.target, GVL_DoomC.MT_ROCKET);
''', None),
("method", "A_BruisAttack", '''METHOD A_BruisAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    damage : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
IF P_CheckMeleeRange(actor) THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_CLAW);
    damage := (GVL_Doom.fbDice.P_Random() MOD 8 + 1) * 10;
    GVL_Doom.fbDamage.P_DamageMobj(actor^.target, actor, actor, damage);
    RETURN;
END_IF
// launch a missile
GVL_Doom.fbThings.P_SpawnMissile(actor, actor^.target, GVL_DoomC.MT_BRUISERSHOT);
''', None),
("method", "A_SkelMissile", '''METHOD A_SkelMissile
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    mo : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
// so missile spawns higher
actor^.z := actor^.z + 16 * GVL_DoomC.FRACUNIT;
mo := GVL_Doom.fbThings.P_SpawnMissile(actor, actor^.target, GVL_DoomC.MT_TRACER);
// back to normal
actor^.z := actor^.z - 16 * GVL_DoomC.FRACUNIT;
mo^.x := mo^.x + mo^.momx;
mo^.y := mo^.y + mo^.momy;
mo^.tracer := actor^.target;
''', None),
("method", "A_Tracer", '''METHOD A_Tracer
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    exact : DWORD;
    dist : DINT;
    slope : DINT;
    dest : POINTER TO mobj_t;
    th : POINTER TO mobj_t;
    dwT1 : DWORD;
    dwT2 : DWORD;
    dwT3 : DWORD;
END_VAR
''', '''IF GVL_Doom.gametic MOD 4 <> 0 THEN
    RETURN;
END_IF
// spawn a puff of smoke behind the rocket
GVL_Doom.fbThings.P_SpawnPuff(actor^.x, actor^.y, actor^.z);
th := GVL_Doom.fbThings.P_SpawnMobj(actor^.x - actor^.momx, actor^.y - actor^.momy, actor^.z, GVL_DoomC.MT_SMOKE);
th^.momz := GVL_DoomC.FRACUNIT;
th^.tics := th^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3);
IF th^.tics < 1 THEN
    th^.tics := 1;
END_IF
// adjust direction
dest := actor^.tracer;
IF dest = 0 OR_ELSE dest^.health <= 0 THEN
    RETURN;
END_IF
// change angle
exact := GVL_Doom.fbGeometry.R_PointToAngle2(actor^.x, actor^.y, dest^.x, dest^.y);
IF exact <> actor^.angle THEN
    dwT1 := exact - actor^.angle;
    IF dwT1 > 16#80000000 THEN
        actor^.angle := actor^.angle - DINT_TO_DWORD(GVL_Doom.TRACEANGLE);
        dwT2 := exact - actor^.angle;
        IF dwT2 < 16#80000000 THEN
            actor^.angle := exact;
        END_IF
    ELSE
        actor^.angle := actor^.angle + DINT_TO_DWORD(GVL_Doom.TRACEANGLE);
        dwT3 := exact - actor^.angle;
        IF dwT3 > 16#80000000 THEN
            actor^.angle := exact;
        END_IF
    END_IF
END_IF
exact := SHR(actor^.angle, GVL_DoomC.ANGLETOFINESHIFT);
actor^.momx := DoomMul(actor^.info^.speed, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(exact)]);
actor^.momy := DoomMul(actor^.info^.speed, GVL_Doom.arFinesine[DWORD_TO_DINT(exact)]);
// change slope
dist := GVL_Doom.fbGeometry.P_AproxDistance(dest^.x - actor^.x, dest^.y - actor^.y);
dist := dist / actor^.info^.speed;
IF dist < 1 THEN
    dist := 1;
END_IF
slope := (dest^.z + 40 * GVL_DoomC.FRACUNIT - actor^.z) / dist;
IF slope < actor^.momz THEN
    actor^.momz := actor^.momz - GVL_DoomC.FRACUNIT / 8;
ELSE
    actor^.momz := actor^.momz + GVL_DoomC.FRACUNIT / 8;
END_IF
''', None),
("method", "A_SkelWhoosh", '''METHOD A_SkelWhoosh
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_SKESWG);
''', None),
("method", "A_SkelFist", '''METHOD A_SkelFist
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    damage : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
IF P_CheckMeleeRange(actor) THEN
    damage := (GVL_Doom.fbDice.P_Random() MOD 10 + 1) * 6;
    GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_SKEPCH);
    GVL_Doom.fbDamage.P_DamageMobj(actor^.target, actor, actor, damage);
END_IF
''', None),
("method", "PIT_VileCheck", '''METHOD PIT_VileCheck : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    maxdist : DINT;
    xCheck : BOOL;
END_VAR
''', '''IF (thing^.flags AND GVL_DoomC.MF_CORPSE) = 0 THEN
    // not a monster
    PIT_VileCheck := TRUE;
    RETURN;
END_IF
IF thing^.tics <> -1 THEN
    // not lying still yet
    PIT_VileCheck := TRUE;
    RETURN;
END_IF
IF thing^.info^.raisestate = GVL_DoomC.S_NULL THEN
    // monster doesn't have a raise state
    PIT_VileCheck := TRUE;
    RETURN;
END_IF
maxdist := thing^.info^.radius + GVL_Doom.arMobjinfo[GVL_DoomC.MT_VILE].radius;
IF ABS(thing^.x - GVL_Doom.viletryx) > maxdist OR_ELSE ABS(thing^.y - GVL_Doom.viletryy) > maxdist THEN
    // not actually touching
    PIT_VileCheck := TRUE;
    RETURN;
END_IF
GVL_Doom.corpsehit := thing;
GVL_Doom.corpsehit^.momy := 0;
GVL_Doom.corpsehit^.momx := GVL_Doom.corpsehit^.momy;
GVL_Doom.corpsehit^.height := GVL_Doom.corpsehit^.height * 4;
xCheck := GVL_Doom.fbMoves.P_CheckPosition(GVL_Doom.corpsehit, GVL_Doom.corpsehit^.x, GVL_Doom.corpsehit^.y);
GVL_Doom.corpsehit^.height := DoomShr(GVL_Doom.corpsehit^.height, 2);
IF NOT xCheck THEN
    // doesn't fit here
    PIT_VileCheck := TRUE;
    RETURN;
END_IF
// got one, so stop checking
PIT_VileCheck := FALSE;
''', "BOOL"),
("method", "A_VileChase", '''// Check for ressurecting a body
METHOD A_VileChase
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    xl : DINT;
    xh : DINT;
    yl : DINT;
    yh : DINT;
    bx : DINT;
    by1 : DINT;
    info : POINTER TO mobjinfo_t;
    temp : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.movedir <> GVL_DoomC.DI_NODIR THEN
    // check for corpses to raise
    GVL_Doom.viletryx := actor^.x + actor^.info^.speed * GVL_Doom.arXspeed[actor^.movedir];
    GVL_Doom.viletryy := actor^.y + actor^.info^.speed * GVL_Doom.arYspeed[actor^.movedir];
    xl := DoomShr(GVL_Doom.viletryx - GVL_Doom.bmaporgx - GVL_DoomC.MAXRADIUS * 2, GVL_DoomC.MAPBLOCKSHIFT);
    xh := DoomShr(GVL_Doom.viletryx - GVL_Doom.bmaporgx + GVL_DoomC.MAXRADIUS * 2, GVL_DoomC.MAPBLOCKSHIFT);
    yl := DoomShr(GVL_Doom.viletryy - GVL_Doom.bmaporgy - GVL_DoomC.MAXRADIUS * 2, GVL_DoomC.MAPBLOCKSHIFT);
    yh := DoomShr(GVL_Doom.viletryy - GVL_Doom.bmaporgy + GVL_DoomC.MAXRADIUS * 2, GVL_DoomC.MAPBLOCKSHIFT);
    GVL_Doom.vileobj := actor;
    bx := xl;
    WHILE bx <= xh DO
        by1 := yl;
        WHILE by1 <= yh DO
            // Call PIT_VileCheck to check
            // whether object is a corpse
            // that canbe raised.
            IF NOT GVL_Doom.fbGeometry.P_BlockThingsIterator(bx, by1, GVL_DoomC.F_PIT_VILE_CHECK) THEN
                // got one!
                temp := actor^.target;
                actor^.target := GVL_Doom.corpsehit;
                A_FaceTarget(actor);
                actor^.target := temp;
                GVL_Doom.fbThings.P_SetMobjState(actor, GVL_DoomC.S_VILE_HEAL1);
                GVL_Doom.fbSounds.S_StartSound(ADR(GVL_Doom.corpsehit^), GVL_DoomC.SFX_SLOP);
                info := GVL_Doom.corpsehit^.info;
                GVL_Doom.fbThings.P_SetMobjState(GVL_Doom.corpsehit, info^.raisestate);
                GVL_Doom.corpsehit^.height := GVL_Doom.corpsehit^.height * 4;
                GVL_Doom.corpsehit^.flags := info^.flags;
                GVL_Doom.corpsehit^.health := info^.spawnhealth;
                GVL_Doom.corpsehit^.target := 0;
                RETURN;
            END_IF
            by1 := by1 + 1;
        END_WHILE
        bx := bx + 1;
    END_WHILE
END_IF
// Return to normal attack.
A_Chase(actor);
''', None),
("method", "A_VileStart", '''METHOD A_VileStart
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_VILATK);
''', None),
("method", "A_StartFire", '''METHOD A_StartFire
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_FLAMST);
A_Fire(actor);
''', None),
("method", "A_FireCrackle", '''METHOD A_FireCrackle
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_FLAME);
A_Fire(actor);
''', None),
("method", "A_Fire", '''METHOD A_Fire
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    dest : POINTER TO mobj_t;
    target : POINTER TO mobj_t;
    an : DWORD;
END_VAR
''', '''dest := actor^.tracer;
IF dest = 0 THEN
    RETURN;
END_IF
target := GVL_Doom.fbThings.P_SubstNullMobj(actor^.target);
// don't move it if the vile lost sight
IF NOT GVL_Doom.fbSight.P_CheckSight(target, dest) THEN
    RETURN;
END_IF
an := SHR(dest^.angle, GVL_DoomC.ANGLETOFINESHIFT);
GVL_Doom.fbGeometry.P_UnsetThingPosition(actor);
actor^.x := dest^.x + DoomMul(24 * GVL_DoomC.FRACUNIT, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(an)]);
actor^.y := dest^.y + DoomMul(24 * GVL_DoomC.FRACUNIT, GVL_Doom.arFinesine[DWORD_TO_DINT(an)]);
actor^.z := dest^.z;
GVL_Doom.fbGeometry.P_SetThingPosition(actor);
''', None),
("method", "A_VileTarget", '''// Spawn the hellfire
METHOD A_VileTarget
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    fog : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
fog := GVL_Doom.fbThings.P_SpawnMobj(actor^.target^.x, actor^.target^.x, actor^.target^.z, GVL_DoomC.MT_FIRE);
actor^.tracer := fog;
fog^.target := actor;
fog^.tracer := actor^.target;
A_Fire(fog);
''', None),
("method", "A_VileAttack", '''METHOD A_VileAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    fire : POINTER TO mobj_t;
    an : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
IF NOT GVL_Doom.fbSight.P_CheckSight(actor, actor^.target) THEN
    RETURN;
END_IF
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_BAREXP);
GVL_Doom.fbDamage.P_DamageMobj(actor^.target, actor, actor, 20);
actor^.target^.momz := 1000 * GVL_DoomC.FRACUNIT / actor^.target^.info^.mass;
an := DWORD_TO_DINT(SHR(actor^.angle, GVL_DoomC.ANGLETOFINESHIFT));
fire := actor^.tracer;
IF fire = 0 THEN
    RETURN;
END_IF
// move the fire between the vile and the player
fire^.x := actor^.target^.x - DoomMul(24 * GVL_DoomC.FRACUNIT, GVL_Doom.arFinesine[2048 + an]);
fire^.y := actor^.target^.y - DoomMul(24 * GVL_DoomC.FRACUNIT, GVL_Doom.arFinesine[an]);
GVL_Doom.fbMoves.P_RadiusAttack(fire, actor, 70);
''', None),
("method", "A_FatRaise", '''// Mancubus attack,
// firing three missiles (bruisers)
// in three different directions?
// Doesn't look like it.
METHOD A_FatRaise
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''A_FaceTarget(actor);
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_MANATK);
''', None),
("method", "A_FatAttack1", '''METHOD A_FatAttack1
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    mo : POINTER TO mobj_t;
    target : POINTER TO mobj_t;
    an : DINT;
END_VAR
''', '''A_FaceTarget(actor);
// Change direction  to ...
actor^.angle := actor^.angle + 16#8000000;
target := GVL_Doom.fbThings.P_SubstNullMobj(actor^.target);
GVL_Doom.fbThings.P_SpawnMissile(actor, target, GVL_DoomC.MT_FATSHOT);
mo := GVL_Doom.fbThings.P_SpawnMissile(actor, target, GVL_DoomC.MT_FATSHOT);
mo^.angle := mo^.angle + 16#8000000;
an := DWORD_TO_DINT(SHR(mo^.angle, GVL_DoomC.ANGLETOFINESHIFT));
mo^.momx := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[2048 + an]);
mo^.momy := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[an]);
''', None),
("method", "A_FatAttack2", '''METHOD A_FatAttack2
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    mo : POINTER TO mobj_t;
    target : POINTER TO mobj_t;
    an : DINT;
END_VAR
''', '''A_FaceTarget(actor);
// Now here choose opposite deviation.
actor^.angle := actor^.angle - 16#8000000;
target := GVL_Doom.fbThings.P_SubstNullMobj(actor^.target);
GVL_Doom.fbThings.P_SpawnMissile(actor, target, GVL_DoomC.MT_FATSHOT);
mo := GVL_Doom.fbThings.P_SpawnMissile(actor, target, GVL_DoomC.MT_FATSHOT);
mo^.angle := mo^.angle - 16#10000000;
an := DWORD_TO_DINT(SHR(mo^.angle, GVL_DoomC.ANGLETOFINESHIFT));
mo^.momx := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[2048 + an]);
mo^.momy := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[an]);
''', None),
("method", "A_FatAttack3", '''METHOD A_FatAttack3
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    mo : POINTER TO mobj_t;
    target : POINTER TO mobj_t;
    an : DINT;
END_VAR
''', '''A_FaceTarget(actor);
target := GVL_Doom.fbThings.P_SubstNullMobj(actor^.target);
mo := GVL_Doom.fbThings.P_SpawnMissile(actor, target, GVL_DoomC.MT_FATSHOT);
mo^.angle := mo^.angle - 16#4000000;
an := DWORD_TO_DINT(SHR(mo^.angle, GVL_DoomC.ANGLETOFINESHIFT));
mo^.momx := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[2048 + an]);
mo^.momy := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[an]);
mo := GVL_Doom.fbThings.P_SpawnMissile(actor, target, GVL_DoomC.MT_FATSHOT);
mo^.angle := mo^.angle + 16#4000000;
an := DWORD_TO_DINT(SHR(mo^.angle, GVL_DoomC.ANGLETOFINESHIFT));
mo^.momx := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[2048 + an]);
mo^.momy := DoomMul(mo^.info^.speed, GVL_Doom.arFinesine[an]);
''', None),
("method", "A_SkullAttack", '''// SkullAttack
// Fly at the player like a missile.
METHOD A_SkullAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    dest : POINTER TO mobj_t;
    an : DWORD;
    dist : DINT;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
dest := actor^.target;
actor^.flags := actor^.flags OR GVL_DoomC.MF_SKULLFLY;
GVL_Doom.fbSounds.S_StartSound(ADR(actor^), actor^.info^.attacksound);
A_FaceTarget(actor);
an := SHR(actor^.angle, GVL_DoomC.ANGLETOFINESHIFT);
actor^.momx := DoomMul(GVL_DoomC.SKULLSPEED, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(an)]);
actor^.momy := DoomMul(GVL_DoomC.SKULLSPEED, GVL_Doom.arFinesine[DWORD_TO_DINT(an)]);
dist := GVL_Doom.fbGeometry.P_AproxDistance(dest^.x - actor^.x, dest^.y - actor^.y);
dist := dist / GVL_DoomC.SKULLSPEED;
IF dist < 1 THEN
    dist := 1;
END_IF
actor^.momz := (dest^.z + DoomShr(dest^.height, 1) - actor^.z) / dist;
''', None),
("method", "A_PainShootSkull", '''// Spawn a lost soul and launch it at the target
METHOD A_PainShootSkull
VAR_INPUT
    actor : POINTER TO mobj_t;
    angle : DWORD;
END_VAR
VAR
    x : DINT;
    y : DINT;
    z : DINT;
    newmobj : POINTER TO mobj_t;
    an : DWORD;
    prestep : DINT;
    count : DINT;
    currentthinker : POINTER TO thinker_t;
    pT1 : POINTER TO mobj_t;
    xT1 : BOOL;
END_VAR
''', '''// count total number of skull currently on the level
count := 0;
currentthinker := GVL_Doom.thinkercap.next;
WHILE currentthinker <> ADR(GVL_Doom.thinkercap) DO
    xT1 := currentthinker^.func = GVL_DoomC.F_P_MOBJ_THINKER;
    IF xT1 THEN
        pT1 := ADR(currentthinker^);
        xT1 := pT1^.kind = GVL_DoomC.MT_SKULL;
    END_IF
    IF xT1 THEN
        count := count + 1;
    END_IF
    currentthinker := currentthinker^.next;
END_WHILE
// if there are allready 20 skulls on the level,
// don't spit another one
IF count > 20 THEN
    RETURN;
END_IF
// okay, there's playe for another one
an := SHR(angle, GVL_DoomC.ANGLETOFINESHIFT);
prestep := 4 * GVL_DoomC.FRACUNIT + 3 * (actor^.info^.radius + GVL_Doom.arMobjinfo[GVL_DoomC.MT_SKULL].radius) / 2;
x := actor^.x + DoomMul(prestep, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(an)]);
y := actor^.y + DoomMul(prestep, GVL_Doom.arFinesine[DWORD_TO_DINT(an)]);
z := actor^.z + 8 * GVL_DoomC.FRACUNIT;
newmobj := GVL_Doom.fbThings.P_SpawnMobj(x, y, z, GVL_DoomC.MT_SKULL);
// Check for movements.
IF NOT GVL_Doom.fbMoves.P_TryMove(newmobj, newmobj^.x, newmobj^.y) THEN
    // kill it immediately
    GVL_Doom.fbDamage.P_DamageMobj(newmobj, actor, actor, 10000);
    RETURN;
END_IF
newmobj^.target := actor^.target;
A_SkullAttack(newmobj);
''', None),
("method", "A_PainAttack", '''// Spawn a lost soul and launch it at the target
METHOD A_PainAttack
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.target = 0 THEN
    RETURN;
END_IF
A_FaceTarget(actor);
A_PainShootSkull(actor, actor^.angle);
''', None),
("method", "A_PainDie", '''METHOD A_PainDie
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''A_Fall(actor);
A_PainShootSkull(actor, actor^.angle + GVL_DoomC.ANG90);
A_PainShootSkull(actor, actor^.angle + GVL_DoomC.ANG180);
A_PainShootSkull(actor, actor^.angle + GVL_DoomC.ANG270);
''', None),
("method", "A_Scream", '''METHOD A_Scream
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    sound : DINT;
END_VAR
''', '''CASE actor^.info^.deathsound OF
    0:
        RETURN;
    59, 60, 61: // SFX_PODTH1, sfx_podth2, sfx_podth3
        sound := GVL_DoomC.SFX_PODTH1 + GVL_Doom.fbDice.P_Random() MOD 3;
    62, 63: // SFX_BGDTH1, sfx_bgdth2
        sound := GVL_DoomC.SFX_BGDTH1 + GVL_Doom.fbDice.P_Random() MOD 2;
ELSE
    sound := actor^.info^.deathsound;
END_CASE
// Check for bosses.
IF (actor^.kind = GVL_DoomC.MT_SPIDER) OR (actor^.kind = GVL_DoomC.MT_CYBORG) THEN
    // full volume
    GVL_Doom.fbSounds.S_StartSound(0, sound);
ELSE
    GVL_Doom.fbSounds.S_StartSound(ADR(actor^), sound);
END_IF
''', None),
("method", "A_XScream", '''METHOD A_XScream
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(actor^), GVL_DoomC.SFX_SLOP);
''', None),
("method", "A_Pain", '''METHOD A_Pain
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''IF actor^.info^.painsound <> 0 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(actor^), actor^.info^.painsound);
END_IF
''', None),
("method", "A_Fall", '''METHOD A_Fall
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
''', '''// actor is on ground, it can be walked over
actor^.flags := actor^.flags AND NOT GVL_DoomC.MF_SOLID;
''', None),
("method", "A_Explode", '''METHOD A_Explode
VAR_INPUT
    thingy : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbMoves.P_RadiusAttack(thingy, thingy^.target, 128);
''', None),
("method", "CheckBossEnd", '''// Check whether the death of the specified monster type is allowed
// to trigger the end of episode special action.
// This behavior changed in v1.9, the most notable effect of which
// was to break uac_dead.wad
METHOD CheckBossEnd : BOOL
VAR_INPUT
    motype : DINT;
END_VAR
''', '''IF GVL_Doom.gameversion < GVL_DoomC.EXE_ULTIMATE THEN
    IF GVL_Doom.gamemap <> 8 THEN
        CheckBossEnd := FALSE;
        RETURN;
    END_IF
    // Baron death on later episodes is nothing special.
    IF motype = GVL_DoomC.MT_BRUISER AND_THEN GVL_Doom.gameepisode <> 1 THEN
        CheckBossEnd := FALSE;
        RETURN;
    END_IF
    CheckBossEnd := TRUE;
    RETURN;
ELSE
    // New logic that appeared in Ultimate Doom.
    // Looks like the logic was overhauled while adding in the
    // episode 4 support.  Now bosses only trigger on their
    // specific episode.
    CASE GVL_Doom.gameepisode OF
        1:
            CheckBossEnd := GVL_Doom.gamemap = 8 AND_THEN motype = GVL_DoomC.MT_BRUISER;
            RETURN;
        2:
            CheckBossEnd := GVL_Doom.gamemap = 8 AND_THEN motype = GVL_DoomC.MT_CYBORG;
            RETURN;
        3:
            CheckBossEnd := GVL_Doom.gamemap = 8 AND_THEN motype = GVL_DoomC.MT_SPIDER;
            RETURN;
        4:
            CheckBossEnd := (GVL_Doom.gamemap = 6 AND_THEN motype = GVL_DoomC.MT_CYBORG) OR_ELSE (GVL_Doom.gamemap = 8 AND_THEN motype = GVL_DoomC.MT_SPIDER);
            RETURN;
    ELSE
        CheckBossEnd := GVL_Doom.gamemap = 8;
        RETURN;
    END_CASE
END_IF
''', "BOOL"),
("method", "A_BossDeath", '''// Possibly trigger special effects
// if on first boss level
METHOD A_BossDeath
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    th : POINTER TO thinker_t;
    mo2 : POINTER TO mobj_t;
    junk : line_t;
    i : DINT;
END_VAR
''', '''IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    IF GVL_Doom.gamemap <> 7 THEN
        RETURN;
    END_IF
    IF mo^.kind <> GVL_DoomC.MT_FATSO AND_THEN mo^.kind <> GVL_DoomC.MT_BABY THEN
        RETURN;
    END_IF
ELSE
    IF NOT CheckBossEnd(mo^.kind) THEN
        RETURN;
    END_IF
END_IF
// make sure there is a player alive for victory
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] AND_THEN GVL_Doom.arPlayers[i].health > 0 THEN
        EXIT;
    END_IF
END_FOR
IF i = GVL_DoomC.MAXPLAYERS THEN
    // no one left alive, so do not end game
    RETURN;
END_IF
// scan the remaining thinkers to see
// if all bosses are dead
th := GVL_Doom.thinkercap.next;
WHILE th <> ADR(GVL_Doom.thinkercap) DO
    IF th^.func <> GVL_DoomC.F_P_MOBJ_THINKER THEN
        th := th^.next;
        CONTINUE;
    END_IF
    mo2 := ADR(th^);
    IF mo2 <> mo AND_THEN mo2^.kind = mo^.kind AND_THEN mo2^.health > 0 THEN
        // other boss not dead
        RETURN;
    END_IF
    th := th^.next;
END_WHILE
// victory!
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    IF GVL_Doom.gamemap = 7 THEN
        IF mo^.kind = GVL_DoomC.MT_FATSO THEN
            junk.tag := 666;
            GVL_Doom.fbFloors.EV_DoFloor(ADR(junk), GVL_DoomC.LOWER_FLOOR_TO_LOWEST);
            RETURN;
        END_IF
        IF mo^.kind = GVL_DoomC.MT_BABY THEN
            junk.tag := 667;
            GVL_Doom.fbFloors.EV_DoFloor(ADR(junk), GVL_DoomC.RAISE_TO_TEXTURE);
            RETURN;
        END_IF
    END_IF
ELSE
    CASE GVL_Doom.gameepisode OF
        1:
            junk.tag := 666;
            GVL_Doom.fbFloors.EV_DoFloor(ADR(junk), GVL_DoomC.LOWER_FLOOR_TO_LOWEST);
            RETURN;
        4:
            CASE GVL_Doom.gamemap OF
                6:
                    junk.tag := 666;
                    GVL_Doom.fbDoors.EV_DoDoor(ADR(junk), GVL_DoomC.VLD_BLAZE_OPEN);
                    RETURN;
                8:
                    junk.tag := 666;
                    GVL_Doom.fbFloors.EV_DoFloor(ADR(junk), GVL_DoomC.LOWER_FLOOR_TO_LOWEST);
                    RETURN;
            END_CASE
    END_CASE
END_IF
GVL_Doom.fbGame.G_ExitLevel();
''', None),
("method", "A_Hoof", '''METHOD A_Hoof
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_HOOF);
A_Chase(mo);
''', None),
("method", "A_Metal", '''METHOD A_Metal
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_METAL);
A_Chase(mo);
''', None),
("method", "A_BabyMetal", '''METHOD A_BabyMetal
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_BSPWLK);
A_Chase(mo);
''', None),
("method", "A_OpenShotgun2", '''METHOD A_OpenShotgun2
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_DBOPN);
''', None),
("method", "A_LoadShotgun2", '''METHOD A_LoadShotgun2
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_DBLOAD);
''', None),
("method", "A_CloseShotgun2", '''METHOD A_CloseShotgun2
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_DBCLS);
GVL_Doom.fbWeapons.A_ReFire(player, psp);
''', None),
("method", "A_BrainAwake", '''METHOD A_BrainAwake
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    thinker : POINTER TO thinker_t;
    m : POINTER TO mobj_t;
END_VAR
''', '''// find all the target spots
GVL_Doom.numbraintargets := 0;
GVL_Doom.braintargeton := 0;
thinker := GVL_Doom.thinkercap.next;
thinker := GVL_Doom.thinkercap.next;
WHILE thinker <> ADR(GVL_Doom.thinkercap) DO
    IF thinker^.func <> GVL_DoomC.F_P_MOBJ_THINKER THEN
        // not a mobj
        thinker := thinker^.next;
        CONTINUE;
    END_IF
    m := ADR(thinker^);
    IF m^.kind = GVL_DoomC.MT_BOSSTARGET THEN
        IF GVL_Doom.numbraintargets < 32 THEN
            GVL_Doom.arBraintargets[GVL_Doom.numbraintargets] := m;
            GVL_Doom.numbraintargets := GVL_Doom.numbraintargets + 1;
        END_IF
    END_IF
    thinker := thinker^.next;
END_WHILE
GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BOSSIT);
''', None),
("method", "A_BrainPain", '''METHOD A_BrainPain
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BOSPN);
''', None),
("method", "A_BrainScream", '''METHOD A_BrainScream
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    x : DINT;
    y : DINT;
    z : DINT;
    th : POINTER TO mobj_t;
END_VAR
''', '''x := mo^.x - 196 * GVL_DoomC.FRACUNIT;
WHILE x < mo^.x + 320 * GVL_DoomC.FRACUNIT DO
    y := mo^.y - 320 * GVL_DoomC.FRACUNIT;
    z := 128 + GVL_Doom.fbDice.P_Random() * 2 * GVL_DoomC.FRACUNIT;
    th := GVL_Doom.fbThings.P_SpawnMobj(x, y, z, GVL_DoomC.MT_ROCKET);
    th^.momz := GVL_Doom.fbDice.P_Random() * 512;
    GVL_Doom.fbThings.P_SetMobjState(th, GVL_DoomC.S_BRAINEXPLODE1);
    th^.tics := th^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 7);
    IF th^.tics < 1 THEN
        th^.tics := 1;
    END_IF
    x := x + GVL_DoomC.FRACUNIT * 8;
END_WHILE
GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BOSDTH);
''', None),
("method", "A_BrainExplode", '''METHOD A_BrainExplode
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    x : DINT;
    y : DINT;
    z : DINT;
    th : POINTER TO mobj_t;
END_VAR
''', '''x := mo^.x + GVL_Doom.fbDice.P_SubRandom() * 2048;
y := mo^.y;
z := 128 + GVL_Doom.fbDice.P_Random() * 2 * GVL_DoomC.FRACUNIT;
th := GVL_Doom.fbThings.P_SpawnMobj(x, y, z, GVL_DoomC.MT_ROCKET);
th^.momz := GVL_Doom.fbDice.P_Random() * 512;
GVL_Doom.fbThings.P_SetMobjState(th, GVL_DoomC.S_BRAINEXPLODE1);
th^.tics := th^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 7);
IF th^.tics < 1 THEN
    th^.tics := 1;
END_IF
''', None),
("method", "A_BrainDie", '''METHOD A_BrainDie
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbGame.G_ExitLevel();
''', None),
("method", "A_BrainSpit", '''METHOD A_BrainSpit
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    targ : POINTER TO mobj_t;
    newmobj : POINTER TO mobj_t;
END_VAR
''', '''A_BrainSpit_easy := DWORD_TO_DINT(DINT_TO_DWORD(A_BrainSpit_easy) XOR 1);
IF GVL_Doom.gameskill <= GVL_DoomC.SK_EASY AND_THEN A_BrainSpit_easy = 0 THEN
    RETURN;
END_IF
IF GVL_Doom.numbraintargets = 0 THEN
    RETURN;
END_IF
// shoot a cube at current target
targ := GVL_Doom.arBraintargets[GVL_Doom.braintargeton];
GVL_Doom.braintargeton := (GVL_Doom.braintargeton + 1) MOD GVL_Doom.numbraintargets;
// spawn brain missile
newmobj := GVL_Doom.fbThings.P_SpawnMissile(mo, targ, GVL_DoomC.MT_SPAWNSHOT);
newmobj^.target := targ;
IF newmobj^.momy <> 0 THEN
    newmobj^.reactiontime := (targ^.y - mo^.y) / newmobj^.momy / newmobj^.state^.tics;
ELSE
    // DOOM crashed here
    newmobj^.reactiontime := 100;
END_IF
GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BOSPIT);
''', None),
("method", "A_SpawnSound", '''// travelling cube sound
METHOD A_SpawnSound
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_BOSCUB);
A_SpawnFly(mo);
''', None),
("method", "A_SpawnFly", '''METHOD A_SpawnFly
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    newmobj : POINTER TO mobj_t;
    fog : POINTER TO mobj_t;
    targ : POINTER TO mobj_t;
    r1 : DINT;
    kind : DINT;
END_VAR
''', '''mo^.reactiontime := mo^.reactiontime - 1;
IF mo^.reactiontime <> 0 THEN
    // still flying
    RETURN;
END_IF
targ := GVL_Doom.fbThings.P_SubstNullMobj(mo^.target);
// First spawn teleport fog.
fog := GVL_Doom.fbThings.P_SpawnMobj(targ^.x, targ^.y, targ^.z, GVL_DoomC.MT_SPAWNFIRE);
GVL_Doom.fbSounds.S_StartSound(ADR(fog^), GVL_DoomC.SFX_TELEPT);
// Randomly select monster to spawn.
r1 := GVL_Doom.fbDice.P_Random();
// Probability distribution (kind of :),
// decreasing likelihood.
IF r1 < 50 THEN
    kind := GVL_DoomC.MT_TROOP;
ELSIF r1 < 90 THEN
    kind := GVL_DoomC.MT_SERGEANT;
ELSIF r1 < 120 THEN
    kind := GVL_DoomC.MT_SHADOWS;
ELSIF r1 < 130 THEN
    kind := GVL_DoomC.MT_PAIN;
ELSIF r1 < 160 THEN
    kind := GVL_DoomC.MT_HEAD;
ELSIF r1 < 162 THEN
    kind := GVL_DoomC.MT_VILE;
ELSIF r1 < 172 THEN
    kind := GVL_DoomC.MT_UNDEAD;
ELSIF r1 < 192 THEN
    kind := GVL_DoomC.MT_BABY;
ELSIF r1 < 222 THEN
    kind := GVL_DoomC.MT_FATSO;
ELSIF r1 < 246 THEN
    kind := GVL_DoomC.MT_KNIGHT;
ELSE
    kind := GVL_DoomC.MT_BRUISER;
END_IF
newmobj := GVL_Doom.fbThings.P_SpawnMobj(targ^.x, targ^.y, targ^.z, kind);
IF P_LookForPlayers(newmobj, TRUE) THEN
    GVL_Doom.fbThings.P_SetMobjState(newmobj, newmobj^.info^.seestate);
END_IF
// telefrag anything in this spot
GVL_Doom.fbMoves.P_TeleportMove(newmobj, newmobj^.x, newmobj^.y);
// remove self (i.e., cube).
GVL_Doom.fbThings.P_RemoveMobj(mo);
''', None),
("method", "A_PlayerScream", '''METHOD A_PlayerScream
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    sound : DINT;
END_VAR
''', '''// Default death sound.
sound := GVL_DoomC.SFX_PLDETH;
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL AND_THEN mo^.health < -50 THEN
    // IF THE PLAYER DIES
    // LESS THAN -50% WITHOUT GIBBING
    sound := GVL_DoomC.SFX_PDIEHI;
END_IF
GVL_Doom.fbSounds.S_StartSound(ADR(mo^), sound);
''', None),
("method", "P_RecursiveSound", '''METHOD P_RecursiveSound
VAR_INPUT
    sec : POINTER TO sector_t;
    soundblocks : DINT;
END_VAR
VAR
    i : DINT;
    first : DINT;
    last : DINT;
    check : POINTER TO line_t;
    other : POINTER TO sector_t;
END_VAR
''', '''first := 0;
last := 0;
GVL_Doom.arSoundlist[0] := sec;
GVL_Doom.arSoundlevel[0] := soundblocks;
WHILE first <= last DO
    sec := GVL_Doom.arSoundlist[DWORD_TO_DINT(DINT_TO_DWORD(first) AND 16#FFF)];
    soundblocks := GVL_Doom.arSoundlevel[DWORD_TO_DINT(DINT_TO_DWORD(first) AND 16#FFF)];
    first := first + 1;
    // already flooded?
    IF sec^.validcount = GVL_Doom.validcount AND_THEN sec^.soundtraversed <= soundblocks + 1 THEN
        CONTINUE;
    END_IF
    // wake up all monsters in this sector
    sec^.validcount := GVL_Doom.validcount;
    sec^.soundtraversed := soundblocks + 1;
    sec^.soundtarget := GVL_Doom.soundtarget;
    i := 0;
    WHILE i < sec^.linecount DO
        check := sec^.lines[i];
        IF (check^.flags AND GVL_DoomC.ML_TWOSIDED) = 0 THEN
            i := i + 1;
            CONTINUE;
        END_IF
        GVL_Doom.fbGeometry.P_LineOpening(check);
        IF GVL_Doom.openrange <= 0 THEN
            // closed door
            i := i + 1;
            CONTINUE;
        END_IF
        IF GVL_Doom.sides[INT_TO_DINT(check^.arSidenum[0])].sector = sec THEN
            other := GVL_Doom.sides[INT_TO_DINT(check^.arSidenum[1])].sector;
        ELSE
            other := GVL_Doom.sides[INT_TO_DINT(check^.arSidenum[0])].sector;
        END_IF
        IF last - first >= 4094 THEN
            // the list is full
            RETURN;
        END_IF
        IF (check^.flags AND GVL_DoomC.ML_SOUNDBLOCK) <> 0 THEN
            IF soundblocks = 0 THEN
                last := last + 1;
                GVL_Doom.arSoundlist[DWORD_TO_DINT(DINT_TO_DWORD(last) AND 16#FFF)] := other;
                GVL_Doom.arSoundlevel[DWORD_TO_DINT(DINT_TO_DWORD(last) AND 16#FFF)] := 1;
            END_IF
        ELSE
            last := last + 1;
            GVL_Doom.arSoundlist[DWORD_TO_DINT(DINT_TO_DWORD(last) AND 16#FFF)] := other;
            GVL_Doom.arSoundlevel[DWORD_TO_DINT(DINT_TO_DWORD(last) AND 16#FFF)] := soundblocks;
        END_IF
        i := i + 1;
    END_WHILE
END_WHILE
''', None),
("method", "A_Look", '''// Stay in state until a player is sighted.
METHOD A_Look
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    targ : POINTER TO mobj_t;
    xSeeyou : BOOL;
    sound : DINT;
END_VAR
''', '''// any shot will wake up
actor^.threshold := 0;
targ := actor^.subsector^.sector^.soundtarget;
xSeeyou := FALSE;
IF targ <> 0 AND_THEN (targ^.flags AND GVL_DoomC.MF_SHOOTABLE) <> 0 THEN
    actor^.target := targ;
    IF (actor^.flags AND GVL_DoomC.MF_AMBUSH) <> 0 THEN
        xSeeyou := GVL_Doom.fbSight.P_CheckSight(actor, actor^.target);
    ELSE
        xSeeyou := TRUE;
    END_IF
END_IF
IF NOT xSeeyou THEN
    IF NOT P_LookForPlayers(actor, FALSE) THEN
        RETURN;
    END_IF
END_IF
// go into chase state
IF actor^.info^.seesound <> 0 THEN
    CASE actor^.info^.seesound OF
        36, 37, 38: // SFX_POSIT1, sfx_posit2, sfx_posit3
            sound := GVL_DoomC.SFX_POSIT1 + GVL_Doom.fbDice.P_Random() MOD 3;
        39, 40: // SFX_BGSIT1, sfx_bgsit2
            sound := GVL_DoomC.SFX_BGSIT1 + GVL_Doom.fbDice.P_Random() MOD 2;
    ELSE
        sound := actor^.info^.seesound;
    END_CASE
    IF (actor^.kind = GVL_DoomC.MT_SPIDER) OR (actor^.kind = GVL_DoomC.MT_CYBORG) THEN
        // full volume
        GVL_Doom.fbSounds.S_StartSound(0, sound);
    ELSE
        GVL_Doom.fbSounds.S_StartSound(ADR(actor^), sound);
    END_IF
END_IF
GVL_Doom.fbThings.P_SetMobjState(actor, actor^.info^.seestate);
''', None),
("method", "A_Chase", '''// Actor has a melee attack,
// so it tries to close as fast as possible
METHOD A_Chase
VAR_INPUT
    actor : POINTER TO mobj_t;
END_VAR
VAR
    delta : DINT;
    dwT1 : DWORD;
END_VAR
''', '''IF actor^.reactiontime <> 0 THEN
    actor^.reactiontime := actor^.reactiontime - 1;
END_IF
// modify target threshold
IF actor^.threshold <> 0 THEN
    IF actor^.target = 0 OR_ELSE actor^.target^.health <= 0 THEN
        actor^.threshold := 0;
    ELSE
        actor^.threshold := actor^.threshold - 1;
    END_IF
END_IF
// turn towards movement direction if not there yet
IF actor^.movedir < 8 THEN
    actor^.angle := actor^.angle AND 16#E0000000;
    dwT1 := actor^.angle - DINT_TO_DWORD(actor^.movedir * 536870912);
    delta := DWORD_TO_DINT(dwT1);
    IF delta > 0 THEN
        actor^.angle := actor^.angle - GVL_DoomC.ANG90 / 2;
    ELSIF delta < 0 THEN
        actor^.angle := actor^.angle + GVL_DoomC.ANG90 / 2;
    END_IF
END_IF
IF actor^.target = 0 OR_ELSE (actor^.target^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    // look for a new target
    IF P_LookForPlayers(actor, TRUE) THEN
        // got a new target
        RETURN;
    END_IF
    GVL_Doom.fbThings.P_SetMobjState(actor, actor^.info^.spawnstate);
    RETURN;
END_IF
// do not attack twice in a row
IF (actor^.flags AND GVL_DoomC.MF_JUSTATTACKED) <> 0 THEN
    actor^.flags := actor^.flags AND NOT GVL_DoomC.MF_JUSTATTACKED;
    IF GVL_Doom.gameskill <> GVL_DoomC.SK_NIGHTMARE AND_THEN NOT GVL_Doom.xFastparm THEN
        P_NewChaseDir(actor);
    END_IF
    RETURN;
END_IF
// check for melee attack
IF actor^.info^.meleestate <> 0 AND_THEN P_CheckMeleeRange(actor) THEN
    IF actor^.info^.attacksound <> 0 THEN
        GVL_Doom.fbSounds.S_StartSound(ADR(actor^), actor^.info^.attacksound);
    END_IF
    GVL_Doom.fbThings.P_SetMobjState(actor, actor^.info^.meleestate);
    RETURN;
END_IF
// check for missile attack
IF actor^.info^.missilestate <> 0 THEN
    IF GVL_Doom.gameskill >= GVL_DoomC.SK_NIGHTMARE OR_ELSE GVL_Doom.xFastparm OR_ELSE actor^.movecount = 0 THEN
        IF P_CheckMissileRange(actor) THEN
            GVL_Doom.fbThings.P_SetMobjState(actor, actor^.info^.missilestate);
            actor^.flags := actor^.flags OR GVL_DoomC.MF_JUSTATTACKED;
            RETURN;
        END_IF
    END_IF
END_IF
// possibly choose another target
IF GVL_Doom.xNetgame AND_THEN actor^.threshold = 0 AND_THEN NOT GVL_Doom.fbSight.P_CheckSight(actor, actor^.target) THEN
    IF P_LookForPlayers(actor, TRUE) THEN
        // got a new target
        RETURN;
    END_IF
END_IF
// chase towards player
actor^.movecount := actor^.movecount - 1;
IF actor^.movecount < 0 OR_ELSE NOT P_Move(actor) THEN
    P_NewChaseDir(actor);
END_IF
// make active sound
IF actor^.info^.activesound <> 0 AND_THEN GVL_Doom.fbDice.P_Random() < 3 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(actor^), actor^.info^.activesound);
END_IF
''', None),
("fb", "FB_DoomEngine", '''// The heart of the game: start, one step per call, and what the display must know.
// From id Software's d_main.c and d_net.c (GPL version 2)
FUNCTION_BLOCK FB_DoomEngine
VAR_OUTPUT
    xReady : BOOL;
END_VAR
VAR
    arSectors : ARRAY[0..8191] OF ST_DoomSector; // for the display
    arSides : ARRAY[0..65535] OF ST_DoomSide;
    arThings : ARRAY[0..32767] OF ST_DoomThing;
    arLineInfo : ARRAY[0..65535] OF BYTE;
    arSpriteNames : ARRAY[0..551] OF BYTE;
    nLevel : DINT;
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once, when the WAD is there, a part per cycle
METHOD Prepare
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.stLink.nState := 1;
IF NOT GVL_Doom.fbFiles.xReady THEN
    GVL_Doom.fbFiles.Prepare();
    RETURN;
END_IF
FillTables();
FindVersion();
GVL_Doom.fbLevel.P_Init();
GVL_Doom.arxPlayeringame[0] := TRUE;
FOR i := 0 TO 3 DO
    GVL_Doom.arPlayers[i].nIndex := i;
END_FOR
GVL_Doom.stLink.nBlocks := 10;
GVL_Doom.stLink.nMessages := 1;
GVL_Doom.stLink.nSfxVolume := 8;
GVL_Doom.stLink.nMusicVolume := 8;
GVL_Doom.stLink.nMouse := 5;
GVL_Doom.skyflatnum := GVL_Doom.fbFiles.R_FlatNumForName('F_SKY1');
GVL_Doom.gamestate := GVL_DoomC.GS_DEMOSCREEN;
GVL_Doom.wipegamestate := GVL_DoomC.GS_DEMOSCREEN;
GVL_Doom.fbSaves.ReadNames();
GVL_Doom.fbSounds.Prepare();
GVL_Doom.fbTitle.D_StartTitle();
Describe();
GVL_Doom.stLink.nState := 2;
xReady := TRUE;
''', None),
("method", "FillTables", '''// ---- unpack the big tables
METHOD PRIVATE FillTables
VAR
    i : DINT;
    n : DINT;
    pTo : POINTER TO DINT;
END_VAR
''', '''// The sine from one quarter of the circle, the tangent from one half
FOR i := 0 TO 2047 DO
    GVL_Doom.arFinesine[i] := GVL_DoomTables.arnQuarter[i];
    GVL_Doom.arFinesine[4095 - i] := GVL_DoomTables.arnQuarter[i];
    GVL_Doom.arFinesine[4096 + i] := -GVL_DoomTables.arnQuarter[i];
    GVL_Doom.arFinesine[8191 - i] := -GVL_DoomTables.arnQuarter[i];
    GVL_Doom.arFinesine[8192 + i] := GVL_DoomTables.arnQuarter[i];
    GVL_Doom.arFinetangent[2048 + i] := GVL_DoomTables.arnTangent[i];
    GVL_Doom.arFinetangent[2047 - i] := -GVL_DoomTables.arnTangent[i];
END_FOR
FOR i := 0 TO 30 DO
    GVL_Doom.arFinesine[GVL_DoomTables.arnOddSine[i * 2]] := GVL_DoomTables.arnOddSine[i * 2 + 1];
END_FOR
pTo := ADR(GVL_Doom.arStates);
FOR i := 0 TO 7735 DO
    pTo[i] := GVL_DoomTables.arnStates[i];
END_FOR
pTo := ADR(GVL_Doom.arMobjinfo);
FOR i := 0 TO 3150 DO
    pTo[i] := GVL_DoomTables.arnThings[i];
END_FOR
pTo := ADR(GVL_Doom.arWeaponinfo);
FOR i := 0 TO 53 DO
    pTo[i] := GVL_DoomTables.arnWeapons[i];
END_FOR
FOR i := 0 TO 137 DO
    FOR n := 0 TO 3 DO
        arSpriteNames[i * 4 + n] := GVL_DoomText.arsSprite[i][n];
    END_FOR
END_FOR
GVL_Doom.stLink.pSectors := ADR(arSectors);
GVL_Doom.stLink.pSides := ADR(arSides);
GVL_Doom.stLink.pThings := ADR(arThings);
GVL_Doom.stLink.pLineInfo := ADR(arLineInfo);
GVL_Doom.stLink.pTextureNow := ADR(GVL_Doom.arTexturetranslation);
GVL_Doom.stLink.pFlatNow := ADR(GVL_Doom.arFlattranslation);
GVL_Doom.stLink.pSpriteNames := ADR(arSpriteNames);
GVL_Doom.stLink.pSine := ADR(GVL_Doom.arFinesine);
GVL_Doom.stLink.pTangent := ADR(GVL_Doom.arFinetangent);
GVL_Doom.stLink.pArcTan := ADR(GVL_DoomTables.arTantoangle);
GVL_Doom.stLink.pGamma := ADR(GVL_DoomTables.arGammatable);
GVL_Doom.stLink.pRandom := ADR(GVL_DoomTables.arRndtable);
GVL_Doom.stLink.pScreen := ADR(GVL_Doom.stLink.arPicture[768]);
GVL_Doom.stLink.pEndText := ADR(GVL_Doom.arEndText);
GVL_Doom.stLink.nSprites := 138;
''', None),
("method", "FindVersion", '''// ---- which DOOM is this?
METHOD PRIVATE FindVersion
VAR
    nName : DINT;
END_VAR
''', '''GVL_Doom.gameversion := GVL_DoomC.EXE_DOOM_1_9;
nName := WadName();
IF GVL_Doom.fbFiles.W_CheckNumForName('MAP01') >= 0 THEN
    GVL_Doom.gamemode := GVL_DoomC.COMMERCIAL;
    GVL_Doom.logical_gamemission := GVL_DoomC.DOOM2;
    IF nName = 1 THEN
        GVL_Doom.logical_gamemission := GVL_DoomC.PACK_TNT;
        GVL_Doom.gameversion := GVL_DoomC.EXE_FINAL;
    ELSIF nName = 2 THEN
        GVL_Doom.logical_gamemission := GVL_DoomC.PACK_PLUT;
        GVL_Doom.gameversion := GVL_DoomC.EXE_FINAL;
    ELSIF nName = 4 THEN
        GVL_Doom.gameversion := GVL_DoomC.EXE_HACX;
    END_IF
ELSE
    GVL_Doom.logical_gamemission := GVL_DoomC.DOOM1;
    IF GVL_Doom.fbFiles.W_CheckNumForName('E4M1') >= 0 THEN
        GVL_Doom.gamemode := GVL_DoomC.RETAIL;
        GVL_Doom.gameversion := GVL_DoomC.EXE_ULTIMATE;
    ELSIF GVL_Doom.fbFiles.W_CheckNumForName('E3M1') >= 0 THEN
        GVL_Doom.gamemode := GVL_DoomC.REGISTERED;
    ELSE
        GVL_Doom.gamemode := GVL_DoomC.SHAREWARE;
    END_IF
    IF nName = 3 THEN
        GVL_Doom.gameversion := GVL_DoomC.EXE_CHEX;
    END_IF
END_IF
GVL_Doom.stLink.nMode := GVL_Doom.gamemode;
GVL_Doom.stLink.nVersion := GVL_Doom.gameversion;
GVL_Doom.stLink.nMission := GVL_Doom.logical_gamemission;
''', None),
("method", "WadName", '''// ---- some games can only be recognized by the name of the file:
// 1 = tnt.wad, 2 = plutonia.wad, 3 = chex.wad, 4 = hacx.wad, 0 = other
METHOD PRIVATE WadName : DINT
VAR
    i : DINT;
    n : DINT;
    nStart : DINT;
    xSame : BOOL;
    sName : STRING(80);
    byLetter : BYTE;
END_VAR
''', '''nStart := 0;
FOR i := 0 TO 78 DO
    IF GVL_Doom.stLink.arWadName[i] = 0 THEN
        EXIT;
    END_IF
    IF GVL_Doom.stLink.arWadName[i] = 47 THEN
        nStart := i + 1; // behind the last /
    END_IF
END_FOR
WadName := 0;
FOR n := 1 TO 4 DO
    sName := GVL_DoomText.arsWadName[n];
    xSame := TRUE;
    FOR i := 0 TO 79 - nStart DO
        byLetter := GVL_Doom.stLink.arWadName[nStart + i];
        IF (byLetter >= 65) AND (byLetter <= 90) THEN
            byLetter := byLetter OR 32;
        END_IF
        IF byLetter <> sName[i] THEN
            xSame := FALSE;
            EXIT;
        END_IF
        IF byLetter = 0 THEN
            EXIT;
        END_IF
    END_FOR
    IF xSame THEN
        WadName := n;
    END_IF
END_FOR
''', "DINT"),
("method", "NextStep", '''// ---- one step of the game, 35 per second
METHOD NextStep
''', '''TakeOver();
GVL_Doom.stLink.nMenuTics := GVL_Doom.stLink.nMenuTics + 1;
GVL_Doom.fbGame.G_BuildTiccmd(ADR(GVL_Doom.arNetcmds[GVL_Doom.consoleplayer]));
IF GVL_Doom.xAdvancedemo THEN
    GVL_Doom.fbTitle.D_DoAdvanceDemo();
END_IF
GVL_Doom.fbGame.G_Ticker();
GVL_Doom.fbSounds.S_UpdateSounds(GVL_Doom.arPlayers[GVL_Doom.consoleplayer].mo); // move positional sounds
Describe();
IF GVL_Doom.sError <> '' THEN
    GVL_Doom.stLink.nState := 4;
    RETURN;
END_IF
GVL_Doom.stLink.nState := 5;
''', None),
("method", "Counted", '''// ---- the display counted along with this step. Now it may draw
METHOD Counted
''', '''TakeOver();
GVL_Doom.gametic := GVL_Doom.gametic + 1;
Describe();
DescribeLevel();
GVL_Doom.stLink.nState := 3;
''', None),
("method", "Drawn", '''// ---- the picture is done
METHOD Drawn
''', '''TakeOver();
GVL_Doom.wipegamestate := GVL_Doom.gamestate;
Describe();
GVL_Doom.stLink.nState := 2;
''', None),
("method", "TakeOver", '''// ---- what the player chose in the menus and on the map, and the keys they did not use
METHOD TakeOver
VAR
    pText : POINTER TO STRING(80);
    nCommand : DINT;
    nAt : DINT;
    stEvent : event_t;
    xUsed : BOOL;
END_VAR
''', '''IF GVL_Doom.stLink.nMessage = 0 THEN
    GVL_Doom.arPlayers[GVL_Doom.statusplayer].message := '';
ELSIF GVL_Doom.stLink.nMessage = 2 THEN
    pText := ADR(GVL_Doom.stLink.arText);
    GVL_Doom.arPlayers[GVL_Doom.statusplayer].message := pText^;
END_IF
GVL_Doom.stLink.nMessage := 3;
// The keys that the menus and the map did not use
WHILE GVL_Doom.stLink.nKeysOut <> GVL_Doom.stLink.nKeysIn DO
    nAt := GVL_Doom.stLink.nKeysOut MOD 32;
    stEvent.data1 := BYTE_TO_DINT(GVL_Doom.stLink.arKeyCode[nAt]);
    IF GVL_Doom.stLink.arKeyDown[nAt] = 0 THEN
        stEvent.kind := GVL_DoomC.EV_KEYUP;
        stEvent.data2 := 0;
    ELSE
        stEvent.kind := GVL_DoomC.EV_KEYDOWN;
        stEvent.data2 := BYTE_TO_DINT(GVL_Doom.stLink.arKeyTyped[nAt]);
    END_IF
    IF GVL_Doom.stLink.arKeyDown[nAt] = 2 THEN
        xUsed := GVL_Doom.fbCheats.ST_Responder(ADR(stEvent)); // the map used it, but it may be part of a cheat
    ELSE
        xUsed := GVL_Doom.fbGame.G_Responder(ADR(stEvent));
    END_IF
    GVL_Doom.stLink.nKeysOut := GVL_Doom.stLink.nKeysOut + 1;
END_WHILE
nCommand := GVL_Doom.stLink.nCommand;
GVL_Doom.stLink.nCommand := 0;
CASE nCommand OF
    1:
        GVL_Doom.fbGame.G_DeferedInitNew(GVL_Doom.stLink.nArg1, GVL_Doom.stLink.nArg2, 1);
    2:
        GVL_Doom.fbSaves.G_LoadGame(GVL_Doom.stLink.nArg1);
    3:
        GVL_Doom.fbSaves.G_SaveGame(GVL_Doom.stLink.nArg1);
    4, 5:
        GVL_Doom.fbTitle.D_StartTitle(); // a PLC goes on: quit also goes back to the title
    6:
        GVL_Doom.fbGame.G_WorldDone();
END_CASE
GVL_Doom.stLink.nDemo := BOOL_TO_DINT((GVL_Doom.gameaction = GVL_DoomC.GA_NOTHING) AND (GVL_Doom.xDemoplayback OR (GVL_Doom.gamestate = GVL_DoomC.GS_DEMOSCREEN)));
''', None),
("method", "CopyName", '''// ---- a name of up to 8 capital letters
METHOD CopyName
VAR_INPUT
    pTo : POINTER TO BYTE;
    pFrom : POINTER TO BYTE;
END_VAR
VAR
    i : DINT;
    xEnd : BOOL;
END_VAR
''', '''FOR i := 0 TO 7 DO
    xEnd := xEnd OR (pFrom[i] = 0);
    IF xEnd THEN
        pTo[i] := 0;
    ELSE
        pTo[i] := pFrom[i];
    END_IF
END_FOR
''', None),
("method", "Describe", '''// ---- what the display must know about the game, all but the level
METHOD PRIVATE Describe
VAR
    i : DINT;
    p : POINTER TO player_t;
    pText : POINTER TO STRING(80);
END_VAR
''', '''p := ADR(GVL_Doom.arPlayers[GVL_Doom.statusplayer]);
GVL_Doom.stLink.nEpisode := GVL_Doom.gameepisode;
GVL_Doom.stLink.nMap := GVL_Doom.gamemap;
GVL_Doom.stLink.nGameState := GVL_Doom.gamestate;
GVL_Doom.stLink.nUserGame := BOOL_TO_DINT(GVL_Doom.xUsergame);
GVL_Doom.stLink.nPaused := BOOL_TO_DINT(GVL_Doom.xPaused);
GVL_Doom.stLink.nDemo := BOOL_TO_DINT((GVL_Doom.gameaction = GVL_DoomC.GA_NOTHING) AND (GVL_Doom.xDemoplayback OR (GVL_Doom.gamestate = GVL_DoomC.GS_DEMOSCREEN)));
GVL_Doom.stLink.nWipe := BOOL_TO_DINT(GVL_Doom.gamestate <> GVL_Doom.wipegamestate);
GVL_Doom.stLink.nGameTic := GVL_Doom.gametic;
GVL_Doom.stLink.nPressed := GVL_Doom.scorepressed;
GVL_Doom.stLink.nMessage := BOOL_TO_DINT(p^.message <> '');
IF GVL_Doom.stLink.nMessage = 1 THEN
    pText := ADR(GVL_Doom.stLink.arText);
    pText^ := p^.message;
END_IF

GVL_Doom.stLink.nHealth := p^.health;
GVL_Doom.stLink.nArmor := p^.armorpoints;
GVL_Doom.stLink.nReadyAmmo := GVL_Doom.arWeaponinfo[p^.readyweapon].ammo;
GVL_Doom.stLink.nDamage := p^.damagecount;
GVL_Doom.stLink.nBonus := p^.bonuscount;
GVL_Doom.stLink.nGod := BOOL_TO_DINT(((p^.cheats AND GVL_DoomC.CF_GODMODE) <> 0) OR (p^.arPowers[GVL_DoomC.PW_INVULNERABILITY] <> 0));
GVL_Doom.stLink.nFiring := p^.attackdown;
GVL_Doom.stLink.nStrength := p^.arPowers[GVL_DoomC.PW_STRENGTH];
GVL_Doom.stLink.nSuit := p^.arPowers[GVL_DoomC.PW_IRONFEET];
GVL_Doom.stLink.nAllMap := p^.arPowers[GVL_DoomC.PW_ALLMAP];
FOR i := 0 TO 3 DO
    GVL_Doom.stLink.arnAmmo[i] := p^.arAmmo[i];
    GVL_Doom.stLink.arnMaxAmmo[i] := p^.arMaxammo[i];
END_FOR
FOR i := 0 TO 8 DO
    GVL_Doom.stLink.arnWeapons[i] := BOOL_TO_DINT(p^.arxWeaponowned[i]);
END_FOR
FOR i := 0 TO 5 DO
    GVL_Doom.stLink.arnCards[i] := BOOL_TO_DINT(p^.arxCards[i]);
END_FOR
GVL_Doom.stLink.nAttacked := 0;
IF (GVL_Doom.gamestate = GVL_DoomC.GS_LEVEL) AND (p^.mo <> 0) THEN
    GVL_Doom.stLink.nX := p^.mo^.x;
    GVL_Doom.stLink.nY := p^.mo^.y;
    GVL_Doom.stLink.dwAngle := p^.mo^.angle;
    IF (p^.attacker <> 0) AND (p^.attacker <> p^.mo) THEN
        GVL_Doom.stLink.nAttacked := 1;
        GVL_Doom.stLink.nAttackerX := p^.attacker^.x;
        GVL_Doom.stLink.nAttackerY := p^.attacker^.y;
    END_IF
END_IF

IF GVL_Doom.gamestate = GVL_DoomC.GS_DEMOSCREEN THEN
    CopyName(ADR(GVL_Doom.stLink.arPage), ADR(GVL_Doom.pagename));
ELSIF GVL_Doom.gamestate = GVL_DoomC.GS_FINALE THEN
    GVL_Doom.stLink.nEndStage := GVL_Doom.finalestage;
    GVL_Doom.stLink.nEndCount := DWORD_TO_DINT(GVL_Doom.finalecount);
    IF GVL_Doom.finalestage = GVL_DoomC.F_STAGE_CAST THEN
        pText := ADR(GVL_Doom.arEndText);
        pText^ := GVL_DoomText.arsCast[GVL_Doom.castnum];
        GVL_Doom.stLink.nCastSprite := GVL_Doom.caststate^.sprite;
        GVL_Doom.stLink.nCastFrame := GVL_Doom.caststate^.frame MOD 32768;
    END_IF
END_IF
''', None),
("method", "D_LevelReady", '''// ---- a new level: its title and its lines on the map
METHOD D_LevelReady
VAR
    i : DINT;
    n : DINT;
    sTitle : STRING(63);
END_VAR
''', '''IF (GVL_Doom.numsectors > 8192) OR (GVL_Doom.numsides > 65536) OR (GVL_Doom.numlines > 65536) THEN
    GVL_Doom.sError := 'This level is too big';
    RETURN;
END_IF
FOR i := 0 TO GVL_Doom.numsectors - 1 DO
    GVL_Doom.sectors[i].nIndex := i;
END_FOR
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    GVL_Doom.lines[i].nIndex := i;
    arLineInfo[i] := 0;
    IF (GVL_Doom.lines[i].flags AND GVL_DoomC.ML_MAPPED) <> 0 THEN
        arLineInfo[i] := 1;
    END_IF
END_FOR
IF GVL_Doom.gameversion = GVL_DoomC.EXE_CHEX THEN
    n := GVL_Doom.gamemap - 1;
ELSIF GVL_Doom.logical_gamemission = GVL_DoomC.DOOM1 THEN
    n := (GVL_Doom.gameepisode - 1) * 9 + GVL_Doom.gamemap - 1;
ELSIF GVL_Doom.logical_gamemission = GVL_DoomC.DOOM2 THEN
    n := 45 + GVL_Doom.gamemap - 1;
ELSIF GVL_Doom.logical_gamemission = GVL_DoomC.PACK_PLUT THEN
    n := 45 + 32 + GVL_Doom.gamemap - 1;
ELSE
    n := 45 + 64 + GVL_Doom.gamemap - 1;
END_IF
sTitle := '';
IF (n >= 0) AND (n < 141) THEN
    sTitle := GVL_DoomText.arsTitle[n];
END_IF
FOR i := 0 TO 63 DO
    GVL_Doom.stLink.arTitle[i] := sTitle[i];
    IF sTitle[i] = 0 THEN
        EXIT;
    END_IF
END_FOR
GVL_Doom.stLink.nLevel := GVL_Doom.stLink.nLevel + 1;
''', None),
("method", "DescribeLevel", '''// ---- the level as it is now
METHOD PRIVATE DescribeLevel
VAR
    i : DINT;
    n : DINT;
    pSector : POINTER TO sector_t;
    pSide : POINTER TO side_t;
    pThing : POINTER TO mobj_t;
    p : POINTER TO player_t;
END_VAR
''', '''IF GVL_Doom.gamestate <> GVL_DoomC.GS_LEVEL THEN
    RETURN;
END_IF
n := 0;
pSector := GVL_Doom.sectors;
FOR i := 0 TO GVL_Doom.numsectors - 1 DO
    arSectors[i].nFloor := pSector^.floorheight;
    arSectors[i].nCeiling := pSector^.ceilingheight;
    arSectors[i].nFloorPic := INT_TO_DINT(pSector^.floorpic);
    arSectors[i].nCeilingPic := INT_TO_DINT(pSector^.ceilingpic);
    arSectors[i].nLight := INT_TO_DINT(pSector^.lightlevel);
    arSectors[i].nFirstThing := n;
    pThing := pSector^.thinglist;
    WHILE pThing <> 0 DO
        IF n > 32767 THEN
            EXIT;
        END_IF
        arThings[n].nX := pThing^.x;
        arThings[n].nY := pThing^.y;
        arThings[n].nZ := pThing^.z;
        arThings[n].dwAngle := pThing^.angle;
        arThings[n].nSprite := pThing^.sprite;
        arThings[n].dwFrame := DINT_TO_DWORD(pThing^.frame);
        arThings[n].dwFlags := pThing^.flags;
        n := n + 1;
        pThing := pThing^.snext;
    END_WHILE
    arSectors[i].nThings := n - arSectors[i].nFirstThing;
    pSector := ADR(pSector[1]);
END_FOR
GVL_Doom.stLink.nThings := n;
pSide := GVL_Doom.sides;
FOR i := 0 TO GVL_Doom.numsides - 1 DO
    arSides[i].nOffsetX := pSide^.textureoffset;
    arSides[i].nOffsetY := pSide^.rowoffset;
    arSides[i].nTop := INT_TO_DINT(pSide^.toptexture);
    arSides[i].nBottom := INT_TO_DINT(pSide^.bottomtexture);
    arSides[i].nMiddle := INT_TO_DINT(pSide^.midtexture);
    arSides[i].nSector := pSide^.sector^.nIndex;
    pSide := ADR(pSide[1]);
END_FOR
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    IF GVL_Doom.lines[i].special = 39 THEN
        arLineInfo[i] := arLineInfo[i] OR 2;
    ELSE
        arLineInfo[i] := arLineInfo[i] AND 1;
    END_IF
END_FOR
GVL_Doom.stLink.nSectors := GVL_Doom.numsectors;
GVL_Doom.stLink.nSides := GVL_Doom.numsides;
GVL_Doom.stLink.nLines := GVL_Doom.numlines;

p := ADR(GVL_Doom.arPlayers[GVL_Doom.displayplayer]);
GVL_Doom.stLink.nViewX := p^.mo^.x;
GVL_Doom.stLink.nViewY := p^.mo^.y;
GVL_Doom.stLink.nViewZ := p^.viewz;
GVL_Doom.stLink.dwViewAngle := p^.mo^.angle;
GVL_Doom.stLink.nExtraLight := p^.extralight;
GVL_Doom.stLink.nFixedMap := p^.fixedcolormap;
GVL_Doom.stLink.nViewLight := INT_TO_DINT(p^.mo^.subsector^.sector^.lightlevel);
i := p^.arPowers[GVL_DoomC.PW_INVISIBILITY];
GVL_Doom.stLink.nInvisible := BOOL_TO_DINT((i > 128) OR (i MOD 16 > 7));
GVL_Doom.stLink.nSkyFlat := GVL_Doom.skyflatnum;
GVL_Doom.stLink.nSkyTexture := GVL_Doom.skytexture;
GVL_Doom.stLink.nSideView := 0;
FOR i := 0 TO 1 DO
    IF p^.arPsprites[i].state = 0 THEN
        GVL_Doom.stLink.arWeapon[i * 4] := -1;
        GVL_Doom.stLink.arWeapon[i * 4 + 1] := 0;
    ELSE
        GVL_Doom.stLink.arWeapon[i * 4] := p^.arPsprites[i].state^.sprite;
        GVL_Doom.stLink.arWeapon[i * 4 + 1] := p^.arPsprites[i].state^.frame;
    END_IF
    GVL_Doom.stLink.arWeapon[i * 4 + 2] := p^.arPsprites[i].sx;
    GVL_Doom.stLink.arWeapon[i * 4 + 3] := p^.arPsprites[i].sy;
END_FOR
''', None),
("fb", "FB_DoomFiles", '''// Finds the pieces of the WAD (lumps) and the wall pictures (textures) by name.
// Names are kept as one number of 8 letters, in 4096 short lists
FUNCTION_BLOCK FB_DoomFiles
VAR_OUTPUT
    xReady : BOOL;
END_VAR
VAR CONSTANT
    MAX_LUMPS : DINT := 65536;
    MAX_TEXTURES : DINT := 8192;
END_VAR
VAR
    pWad : POINTER TO BYTE;
    pTable : POINTER TO DINT; // the directory: position, size and name of every lump
    nLumps : DINT;
    nFirstFlat : DINT;
    nTextures : DINT;
    nNext : DINT; // work that is done in Prepare
    arnLumpFirst : ARRAY[0..4095] OF DINT;
    arnLumpNext : ARRAY[0..65535] OF DINT;
    arlwLump : ARRAY[0..65535] OF LWORD;
    arnTextureFirst : ARRAY[0..4095] OF DINT;
    arnTextureNext : ARRAY[0..8191] OF DINT;
    arlwTexture : ARRAY[0..8191] OF LWORD;
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once, before the game starts, a part per cycle
METHOD Prepare
VAR
    i : DINT;
    nAt : DINT;
END_VAR
''', '''IF nNext = 0 THEN
    pWad := GVL_Doom.stLink.pWad;
    pTable := ADR(pWad[GVL_Doom.stLink.nLumpTable]);
    nLumps := MIN(GVL_Doom.stLink.nLumps, MAX_LUMPS);
    FOR i := 0 TO 4095 DO
        arnLumpFirst[i] := -1;
        arnTextureFirst[i] := -1;
    END_FOR
END_IF
// The last lump with a name wins, so it must be the first in its list
FOR i := nNext TO MIN(nNext + 999, nLumps - 1) DO
    arlwLump[i] := NameAt(ADR(pWad[GVL_Doom.stLink.nLumpTable + i * 16 + 8]));
    nAt := Place(arlwLump[i]);
    arnLumpNext[i] := arnLumpFirst[nAt];
    arnLumpFirst[nAt] := i;
END_FOR
nNext := nNext + 1000;
IF nNext < nLumps THEN
    RETURN;
END_IF

nFirstFlat := W_CheckNumForName('F_START') + 1;
AddTextures('TEXTURE1');
AddTextures('TEXTURE2');
// The first texture with a name wins
FOR i := nTextures - 1 TO 0 BY -1 DO
    nAt := Place(arlwTexture[i]);
    arnTextureNext[i] := arnTextureFirst[nAt];
    arnTextureFirst[nAt] := i;
END_FOR
FOR i := 0 TO MAX_TEXTURES - 1 DO
    GVL_Doom.arTexturetranslation[i] := i;
    GVL_Doom.arFlattranslation[i] := i;
END_FOR
xReady := TRUE;
''', None),
("method", "AddTextures", '''// ---- the names of the textures in one lump
METHOD PRIVATE AddTextures
VAR_INPUT
    sName : STRING(8);
END_VAR
VAR
    pLump : POINTER TO BYTE;
    pStart : POINTER TO DINT;
    pHeight : POINTER TO INT;
    n : DINT;
    i : DINT;
END_VAR
''', '''n := W_CheckNumForName(sName);
IF n < 0 THEN
    RETURN;
END_IF
pLump := W_LumpData(n);
pStart := ADR(pLump^);
n := MIN(pStart[0], MAX_TEXTURES - nTextures);
FOR i := 1 TO n DO
    arlwTexture[nTextures] := NameAt(ADR(pLump[pStart[i]]));
    pHeight := ADR(pLump[pStart[i] + 14]);
    GVL_Doom.arTextureheight[nTextures] := INT_TO_DINT(pHeight[0]) * 65536;
    nTextures := nTextures + 1;
END_FOR
''', None),
("method", "NameAt", '''// ---- a name of up to 8 letters as a number, small letters become capitals
METHOD PRIVATE NameAt : LWORD
VAR_INPUT
    pName : POINTER TO BYTE;
END_VAR
VAR
    i : DINT;
    byLetter : BYTE;
END_VAR
''', '''NameAt := 0;
FOR i := 0 TO 7 DO
    byLetter := pName[i];
    IF byLetter = 0 THEN
        EXIT;
    END_IF
    IF (byLetter >= 97) AND (byLetter <= 122) THEN
        byLetter := byLetter AND 223;
    END_IF
    NameAt := SHL(NameAt, 8) OR BYTE_TO_LWORD(byLetter);
END_FOR
''', "LWORD"),
("method", "Place", '''// ---- which of the 4096 lists?
METHOD PRIVATE Place : DINT
VAR_INPUT
    lwName : LWORD;
END_VAR
''', '''lwName := lwName XOR SHR(lwName, 11) XOR SHR(lwName, 23) XOR SHR(lwName, 37);
Place := LWORD_TO_DINT(lwName AND 4095);
''', "DINT"),
("method", "FindLump", '''// ---- the number of a lump, -1 = not there
METHOD PRIVATE FindLump : DINT
VAR_INPUT
    lwName : LWORD;
END_VAR
''', '''FindLump := arnLumpFirst[Place(lwName)];
WHILE FindLump >= 0 DO
    IF arlwLump[FindLump] = lwName THEN
        EXIT;
    END_IF
    FindLump := arnLumpNext[FindLump];
END_WHILE
''', "DINT"),
("method", "FindTexture", '''// ---- the number of a texture, 0 = none, -1 = not there
METHOD PRIVATE FindTexture : DINT
VAR_INPUT
    lwName : LWORD;
    byFirst : BYTE;
END_VAR
''', '''FindTexture := 0;
IF byFirst = 45 THEN
    RETURN; // "-" means no texture
END_IF
FindTexture := arnTextureFirst[Place(lwName)];
WHILE FindTexture >= 0 DO
    IF arlwTexture[FindTexture] = lwName THEN
        EXIT;
    END_IF
    FindTexture := arnTextureNext[FindTexture];
END_WHILE
''', "DINT"),
("method", "W_CheckNumForName", '''METHOD W_CheckNumForName : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
''', '''W_CheckNumForName := FindLump(NameAt(ADR(sName)));
''', "DINT"),
("method", "W_LumpData", '''// ---- where the data of a lump starts
METHOD W_LumpData : POINTER TO BYTE
VAR_INPUT
    lump : DINT;
END_VAR
''', '''W_LumpData := ADR(pWad[pTable[lump * 4]]);
''', "POINTER"),
("method", "W_LumpLength", '''METHOD W_LumpLength : DINT
VAR_INPUT
    lump : DINT;
END_VAR
''', '''W_LumpLength := pTable[lump * 4 + 1];
''', "DINT"),
("method", "W_MapLump", '''// ---- the lump of a level. Also writes its name for the display. -1 = not there
METHOD W_MapLump : DINT
VAR_INPUT
    episode : DINT;
    map : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO 7 DO
    GVL_Doom.stLink.arMapName[i] := 0;
END_FOR
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    GVL_Doom.stLink.arMapName[0] := 77; // MAPxx
    GVL_Doom.stLink.arMapName[1] := 65;
    GVL_Doom.stLink.arMapName[2] := 80;
    GVL_Doom.stLink.arMapName[3] := DINT_TO_BYTE(48 + map / 10);
    GVL_Doom.stLink.arMapName[4] := DINT_TO_BYTE(48 + map MOD 10);
ELSE
    GVL_Doom.stLink.arMapName[0] := 69; // ExMx
    GVL_Doom.stLink.arMapName[1] := DINT_TO_BYTE(48 + episode);
    GVL_Doom.stLink.arMapName[2] := 77;
    GVL_Doom.stLink.arMapName[3] := DINT_TO_BYTE(48 + map);
END_IF
W_MapLump := FindLump(NameAt(ADR(GVL_Doom.stLink.arMapName)));
''', "DINT"),
("method", "R_CheckTextureNumForName", '''METHOD R_CheckTextureNumForName : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
''', '''R_CheckTextureNumForName := FindTexture(NameAt(ADR(sName)), sName[0]);
''', "DINT"),
("method", "R_TextureNumForName", '''METHOD R_TextureNumForName : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
''', '''R_TextureNumForName := FindTexture(NameAt(ADR(sName)), sName[0]);
IF R_TextureNumForName < 0 THEN
    GVL_Doom.sError := CONCAT('Texture not found: ', sName);
    R_TextureNumForName := 0;
END_IF
''', "DINT"),
("method", "R_TextureNumAt", '''METHOD R_TextureNumAt : DINT
VAR_INPUT
    pName : POINTER TO BYTE;
END_VAR
''', '''R_TextureNumAt := FindTexture(NameAt(pName), pName[0]);
IF R_TextureNumAt < 0 THEN
    GVL_Doom.sError := 'A texture of this level is not in the WAD';
    R_TextureNumAt := 0;
END_IF
''', "DINT"),
("method", "R_FlatNumForName", '''METHOD R_FlatNumForName : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
''', '''R_FlatNumForName := R_FlatNumAt(ADR(sName));
''', "DINT"),
("method", "R_FlatNumAt", '''METHOD R_FlatNumAt : DINT
VAR_INPUT
    pName : POINTER TO BYTE;
END_VAR
''', '''R_FlatNumAt := FindLump(NameAt(pName)) - nFirstFlat;
IF (R_FlatNumAt < 0) OR (R_FlatNumAt >= 8192) THEN
    GVL_Doom.sError := 'A floor of this level is not in the WAD';
    R_FlatNumAt := 0;
END_IF
''', "DINT"),
("fb", "FB_DoomFinale", '''// The end of an episode.
// Translated from id Software's f_finale.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomFinale
''', '''
''', None),
("method", "F_Responder", '''METHOD F_Responder : BOOL
VAR_INPUT
    event : POINTER TO event_t;
END_VAR
''', '''IF GVL_Doom.finalestage = GVL_DoomC.F_STAGE_CAST THEN
    F_Responder := F_CastResponder(event);
    RETURN;
END_IF
F_Responder := FALSE;
''', "BOOL"),
("method", "F_StartCast", '''METHOD F_StartCast
''', '''// force a screen wipe
GVL_Doom.wipegamestate := -1;
GVL_Doom.castnum := 0;
GVL_Doom.caststate := ADR(GVL_Doom.arStates[GVL_Doom.arMobjinfo[GVL_Doom.arCasttype[GVL_Doom.castnum]].seestate]);
GVL_Doom.casttics := GVL_Doom.caststate^.tics;
GVL_Doom.xCastdeath := FALSE;
GVL_Doom.finalestage := GVL_DoomC.F_STAGE_CAST;
GVL_Doom.castframes := 0;
GVL_Doom.castonmelee := 0;
GVL_Doom.xCastattacking := FALSE;
GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_EVIL, TRUE);
''', None),
("method", "F_CastResponder", '''METHOD F_CastResponder : BOOL
VAR_INPUT
    ev : POINTER TO event_t;
END_VAR
VAR
    info : POINTER TO mobjinfo_t;
END_VAR
''', '''IF ev^.kind <> GVL_DoomC.EV_KEYDOWN THEN
    F_CastResponder := FALSE;
    RETURN;
END_IF
IF GVL_Doom.xCastdeath THEN
    // already in dying frames
    F_CastResponder := TRUE;
    RETURN;
END_IF
// go into death frame
GVL_Doom.xCastdeath := TRUE;
GVL_Doom.caststate := ADR(GVL_Doom.arStates[GVL_Doom.arMobjinfo[GVL_Doom.arCasttype[GVL_Doom.castnum]].deathstate]);
GVL_Doom.casttics := GVL_Doom.caststate^.tics;
GVL_Doom.castframes := 0;
GVL_Doom.xCastattacking := FALSE;
info := ADR(GVL_Doom.arMobjinfo[GVL_Doom.arCasttype[GVL_Doom.castnum]]);
IF info^.deathsound <> 0 THEN
    GVL_Doom.fbSounds.S_StartSound(0, info^.deathsound);
END_IF
F_CastResponder := TRUE;
''', "BOOL"),
("method", "F_StartFinale", '''METHOD F_StartFinale
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
GVL_Doom.gamestate := GVL_DoomC.GS_FINALE;
GVL_Doom.stLink.nViewActive := 0;
GVL_Doom.stLink.nMapActive := 0;
IF GVL_Doom.logical_gamemission = GVL_DoomC.DOOM1 THEN
    GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_VICTOR, TRUE);
ELSE
    GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_READ_M, TRUE);
END_IF
// Find the right screen and set the text and background
FOR i := 0 TO 21 DO
    IF GVL_Doom.logical_gamemission = GVL_Doom.arTextscreens[i].mission AND_THEN (GVL_Doom.logical_gamemission <> GVL_DoomC.DOOM1 OR_ELSE GVL_Doom.gameepisode = GVL_Doom.arTextscreens[i].episode) AND_THEN (GVL_Doom.gamemap = GVL_Doom.arTextscreens[i].level OR_ELSE (GVL_Doom.gameversion = GVL_DoomC.EXE_CHEX AND_THEN GVL_Doom.gamemap = 5)) THEN
        F_ReadText(i);
    END_IF
END_FOR
GVL_Doom.finalestage := GVL_DoomC.F_STAGE_TEXT;
GVL_Doom.finalecount := 0;
''', None),
("method", "F_Ticker", '''METHOD F_Ticker
VAR
    i : DINT;
END_VAR
''', '''// check for skipping
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL AND_THEN GVL_Doom.finalecount > 16#32 THEN
    // go on to the next level
    FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
        IF GVL_Doom.arPlayers[i].cmd.buttons <> 0 THEN
            EXIT;
        END_IF
    END_FOR
    IF i < GVL_DoomC.MAXPLAYERS THEN
        IF GVL_Doom.gamemap = 30 THEN
            F_StartCast();
        ELSE
            GVL_Doom.gameaction := GVL_DoomC.GA_WORLDDONE;
        END_IF
    END_IF
END_IF
// advance animation
GVL_Doom.finalecount := GVL_Doom.finalecount + 1;
IF GVL_Doom.finalestage = GVL_DoomC.F_STAGE_CAST THEN
    F_CastTicker();
    RETURN;
END_IF
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    RETURN;
END_IF
IF GVL_Doom.finalestage = GVL_DoomC.F_STAGE_TEXT AND_THEN GVL_Doom.finalecount > DINT_TO_DWORD(GVL_Doom.finalelength * GVL_DoomC.TEXTSPEED + GVL_DoomC.TEXTWAIT) THEN
    GVL_Doom.finalecount := 0;
    GVL_Doom.finalestage := GVL_DoomC.F_STAGE_ARTSCREEN;
    // force a wipe
    GVL_Doom.wipegamestate := -1;
    IF GVL_Doom.gameepisode = 3 THEN
        GVL_Doom.fbSounds.S_StartMusic(GVL_DoomC.MUS_BUNNY);
    END_IF
END_IF
''', None),
("method", "F_CastTicker", '''METHOD F_CastTicker
VAR
    sound : DINT;
    info : POINTER TO mobjinfo_t;
    xStopattack : BOOL;
END_VAR
''', '''GVL_Doom.casttics := GVL_Doom.casttics - 1;
IF GVL_Doom.casttics > 0 THEN
    // not time to change state yet
    RETURN;
END_IF
xStopattack := FALSE;
IF GVL_Doom.caststate^.tics = -1 OR_ELSE GVL_Doom.caststate^.nextstate = GVL_DoomC.S_NULL THEN
    // switch from deathstate to next monster
    GVL_Doom.castnum := GVL_Doom.castnum + 1;
    GVL_Doom.xCastdeath := FALSE;
    IF GVL_Doom.castnum > 16 THEN
        GVL_Doom.castnum := 0;
    END_IF
    info := ADR(GVL_Doom.arMobjinfo[GVL_Doom.arCasttype[GVL_Doom.castnum]]);
    IF info^.seesound <> 0 THEN
        GVL_Doom.fbSounds.S_StartSound(0, info^.seesound);
    END_IF
    GVL_Doom.caststate := ADR(GVL_Doom.arStates[GVL_Doom.arMobjinfo[GVL_Doom.arCasttype[GVL_Doom.castnum]].seestate]);
    GVL_Doom.castframes := 0;
ELSIF GVL_Doom.caststate = ADR(GVL_Doom.arStates[GVL_DoomC.S_PLAY_ATK1]) THEN
    // Oh, gross hack!
    xStopattack := TRUE;
ELSE
    // just advance to next state in animation
    GVL_Doom.caststate := ADR(GVL_Doom.arStates[GVL_Doom.caststate^.nextstate]);
    GVL_Doom.castframes := GVL_Doom.castframes + 1;
    // sound hacks....
    CASE GVL_Doom.caststate^.nIndex OF
        154: // S_PLAY_ATK1
            sound := GVL_DoomC.SFX_DSHTGN;
        185: // S_POSS_ATK2
            sound := GVL_DoomC.SFX_PISTOL;
        218, 417, 418, 419, 616, 617: // S_SPOS_ATK2, S_CPOS_ATK2, S_CPOS_ATK3, S_CPOS_ATK4, S_SPID_ATK2, S_SPID_ATK3
            sound := GVL_DoomC.SFX_SHOTGN;
        256: // S_VILE_ATK2
            sound := GVL_DoomC.SFX_VILATK;
        336: // S_SKEL_FIST2
            sound := GVL_DoomC.SFX_SKESWG;
        338: // S_SKEL_FIST4
            sound := GVL_DoomC.SFX_SKEPCH;
        340: // S_SKEL_MISS2
            sound := GVL_DoomC.SFX_SKEATK;
        383, 380, 377, 538, 567, 505: // S_FATT_ATK8, S_FATT_ATK5, S_FATT_ATK2, S_BOSS_ATK2, S_BOS2_ATK2, S_HEAD_ATK2
            sound := GVL_DoomC.SFX_FIRSHT;
        454: // S_TROO_ATK3
            sound := GVL_DoomC.SFX_CLAW;
        486: // S_SARG_ATK2
            sound := GVL_DoomC.SFX_SGTATK;
        590, 710: // S_SKULL_ATK2, S_PAIN_ATK3
            sound := GVL_DoomC.SFX_SKLATK;
        648: // S_BSPI_ATK2
            sound := GVL_DoomC.SFX_PLASMA;
        685, 687, 689: // S_CYBER_ATK2, S_CYBER_ATK4, S_CYBER_ATK6
            sound := GVL_DoomC.SFX_RLAUNC;
    ELSE
        sound := 0;
    END_CASE
    IF sound <> 0 THEN
        GVL_Doom.fbSounds.S_StartSound(0, sound);
    END_IF
END_IF
info := ADR(GVL_Doom.arMobjinfo[GVL_Doom.arCasttype[GVL_Doom.castnum]]);
IF NOT xStopattack THEN
    IF GVL_Doom.castframes = 12 THEN
        // go into attack frame
        GVL_Doom.xCastattacking := TRUE;
        IF GVL_Doom.castonmelee <> 0 THEN
            GVL_Doom.caststate := ADR(GVL_Doom.arStates[info^.meleestate]);
        ELSE
            GVL_Doom.caststate := ADR(GVL_Doom.arStates[info^.missilestate]);
        END_IF
        GVL_Doom.castonmelee := BOOL_TO_DINT(GVL_Doom.castonmelee = 0);
        IF GVL_Doom.caststate = ADR(GVL_Doom.arStates[GVL_DoomC.S_NULL]) THEN
            IF GVL_Doom.castonmelee <> 0 THEN
                GVL_Doom.caststate := ADR(GVL_Doom.arStates[info^.meleestate]);
            ELSE
                GVL_Doom.caststate := ADR(GVL_Doom.arStates[info^.missilestate]);
            END_IF
        END_IF
    END_IF
    IF GVL_Doom.xCastattacking THEN
        xStopattack := GVL_Doom.castframes = 24 OR_ELSE GVL_Doom.caststate = ADR(GVL_Doom.arStates[info^.seestate]);
    END_IF
END_IF
IF xStopattack THEN
    GVL_Doom.xCastattacking := FALSE;
    GVL_Doom.castframes := 0;
    GVL_Doom.caststate := ADR(GVL_Doom.arStates[info^.seestate]);
END_IF
GVL_Doom.casttics := GVL_Doom.caststate^.tics;
IF GVL_Doom.casttics = -1 THEN
    GVL_Doom.casttics := 15;
END_IF
''', None),
("method", "F_ReadText", '''// Puts the story of this end in GVL_Doom.aEndText
METHOD F_ReadText
VAR_INPUT
    screen : DINT;
END_VAR
VAR
    nLine : DINT;
    n : DINT;
    i : DINT;
    sName : STRING(8);
END_VAR
''', '''n := 0;
FOR nLine := GVL_DoomText.arnStory[screen] TO GVL_DoomText.arnStory[screen + 1] - 1 DO
    FOR i := 0 TO 79 DO
        IF (GVL_DoomText.arsStory[nLine][i] = 0) OR (n > 1022) THEN
            EXIT;
        END_IF
        GVL_Doom.arEndText[n] := GVL_DoomText.arsStory[nLine][i];
        n := n + 1;
    END_FOR
    IF (nLine < GVL_DoomText.arnStory[screen + 1] - 1) AND (n < 1023) THEN
        GVL_Doom.arEndText[n] := 10;
        n := n + 1;
    END_IF
END_FOR
GVL_Doom.arEndText[n] := 0;
GVL_Doom.finalelength := n;
sName := GVL_DoomText.arsEndFlat[screen];
GVL_Doom.fbEngine.CopyName(ADR(GVL_Doom.stLink.arEndFlat), ADR(sName));
''', None),
("fb", "FB_DoomFloors", '''// Moving floors and stairs.
// Translated from id Software's p_floor.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomFloors
''', '''
''', None),
("method", "T_MovePlane", '''// FLOORS
// Move a plane (floor or ceiling) and check for crushing
METHOD T_MovePlane : DINT
VAR_INPUT
    sector : POINTER TO sector_t;
    speed : DINT;
    dest : DINT;
    xCrush : BOOL;
    floorOrCeiling : DINT;
    direction : DINT;
END_VAR
VAR
    xFlag : BOOL;
    lastpos : DINT;
END_VAR
''', '''CASE floorOrCeiling OF
    0:
        // FLOOR
        CASE direction OF
            -1:
                // DOWN
                IF sector^.floorheight - speed < dest THEN
                    lastpos := sector^.floorheight;
                    sector^.floorheight := dest;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        sector^.floorheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    END_IF
                    // return crushed;
                    T_MovePlane := GVL_DoomC.PASTDEST;
                    RETURN;
                ELSE
                    lastpos := sector^.floorheight;
                    sector^.floorheight := sector^.floorheight - speed;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        sector^.floorheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                        T_MovePlane := GVL_DoomC.CRUSHED;
                        RETURN;
                    END_IF
                END_IF
            1:
                // UP
                IF sector^.floorheight + speed > dest THEN
                    lastpos := sector^.floorheight;
                    sector^.floorheight := dest;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        sector^.floorheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    END_IF
                    // return crushed;
                    T_MovePlane := GVL_DoomC.PASTDEST;
                    RETURN;
                ELSE
                    // COULD GET CRUSHED
                    lastpos := sector^.floorheight;
                    sector^.floorheight := sector^.floorheight + speed;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        IF xCrush = TRUE THEN
                            T_MovePlane := GVL_DoomC.CRUSHED;
                            RETURN;
                        END_IF
                        sector^.floorheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                        T_MovePlane := GVL_DoomC.CRUSHED;
                        RETURN;
                    END_IF
                END_IF
        END_CASE
    1:
        // CEILING
        CASE direction OF
            -1:
                // DOWN
                IF sector^.ceilingheight - speed < dest THEN
                    lastpos := sector^.ceilingheight;
                    sector^.ceilingheight := dest;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        sector^.ceilingheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    END_IF
                    // return crushed;
                    T_MovePlane := GVL_DoomC.PASTDEST;
                    RETURN;
                ELSE
                    // COULD GET CRUSHED
                    lastpos := sector^.ceilingheight;
                    sector^.ceilingheight := sector^.ceilingheight - speed;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        IF xCrush = TRUE THEN
                            T_MovePlane := GVL_DoomC.CRUSHED;
                            RETURN;
                        END_IF
                        sector^.ceilingheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                        T_MovePlane := GVL_DoomC.CRUSHED;
                        RETURN;
                    END_IF
                END_IF
            1:
                // UP
                IF sector^.ceilingheight + speed > dest THEN
                    lastpos := sector^.ceilingheight;
                    sector^.ceilingheight := dest;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    IF xFlag = TRUE THEN
                        sector^.ceilingheight := lastpos;
                        GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                    END_IF
                    // return crushed;
                    T_MovePlane := GVL_DoomC.PASTDEST;
                    RETURN;
                ELSE
                    lastpos := sector^.ceilingheight;
                    sector^.ceilingheight := sector^.ceilingheight + speed;
                    xFlag := GVL_Doom.fbMoves.P_ChangeSector(sector, xCrush);
                END_IF
        END_CASE
END_CASE
// UNUSED
T_MovePlane := GVL_DoomC.OK;
''', "DINT"),
("method", "T_MoveFloor", '''// MOVE A FLOOR TO IT'S DESTINATION (UP OR DOWN)
METHOD T_MoveFloor
VAR_INPUT
    floor : POINTER TO floormove_t;
END_VAR
VAR
    res : DINT;
END_VAR
''', '''res := T_MovePlane(floor^.sector, floor^.speed, floor^.floordestheight, floor^.xCrush, 0, floor^.direction);
IF (GVL_Doom.leveltime MOD 8 = 0) THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(floor^.sector^.soundorg), GVL_DoomC.SFX_STNMOV);
END_IF
IF res = GVL_DoomC.PASTDEST THEN
    floor^.sector^.specialdata := 0;
    IF floor^.direction = 1 THEN
        CASE floor^.kind OF
            11: // DONUT_RAISE
                floor^.sector^.special := DINT_TO_INT(floor^.newspecial);
                floor^.sector^.floorpic := floor^.texture;
        END_CASE
    ELSIF floor^.direction = -1 THEN
        CASE floor^.kind OF
            6: // LOWER_AND_CHANGE
                floor^.sector^.special := DINT_TO_INT(floor^.newspecial);
                floor^.sector^.floorpic := floor^.texture;
        END_CASE
    END_IF
    GVL_Doom.fbThinkers.P_RemoveThinker(ADR(floor^.thinker));
    GVL_Doom.fbSounds.S_StartSound(ADR(floor^.sector^.soundorg), GVL_DoomC.SFX_PSTOP);
END_IF
''', None),
("method", "EV_DoFloor", '''// HANDLE FLOOR TYPES
METHOD EV_DoFloor : DINT
VAR_INPUT
    line : POINTER TO line_t;
    floortype : DINT;
END_VAR
VAR
    secnum : DINT;
    rtn : DINT;
    i : DINT;
    sec : POINTER TO sector_t;
    floor : POINTER TO floormove_t;
    minsize : DINT;
    side : POINTER TO side_t;
    pT1 : POINTER TO side_t;
END_VAR
''', '''secnum := -1;
rtn := 0;
WHILE TRUE DO
    secnum := GVL_Doom.fbSpecials.P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    sec := ADR(GVL_Doom.sectors[secnum]);
    // ALREADY MOVING?  IF SO, KEEP GOING...
    IF sec^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    // new floor thinker
    rtn := 1;
    GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(floormove_t)));
    floor := ADR(GVL_Doom.pTaken^);
    GVL_Doom.fbThinkers.P_AddThinker(ADR(floor^.thinker));
    sec^.specialdata := ADR(floor^);
    floor^.thinker.func := GVL_DoomC.F_T_MOVE_FLOOR;
    floor^.kind := floortype;
    floor^.xCrush := FALSE;
    CASE floortype OF
        0: // LOWER_FLOOR
            floor^.direction := -1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindHighestFloorSurrounding(sec);
        1: // LOWER_FLOOR_TO_LOWEST
            floor^.direction := -1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindLowestFloorSurrounding(sec);
        2: // TURBO_LOWER
            floor^.direction := -1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED * 4;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindHighestFloorSurrounding(sec);
            IF floor^.floordestheight <> sec^.floorheight THEN
                floor^.floordestheight := floor^.floordestheight + 8 * GVL_DoomC.FRACUNIT;
            END_IF
        9: // RAISE_FLOOR_CRUSH
            floor^.xCrush := TRUE;
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
            IF floor^.floordestheight > sec^.ceilingheight THEN
                floor^.floordestheight := sec^.ceilingheight;
            END_IF
            floor^.floordestheight := floor^.floordestheight - 8 * GVL_DoomC.FRACUNIT * BOOL_TO_DINT(floortype = GVL_DoomC.RAISE_FLOOR_CRUSH);
        3: // RAISE_FLOOR
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindLowestCeilingSurrounding(sec);
            IF floor^.floordestheight > sec^.ceilingheight THEN
                floor^.floordestheight := sec^.ceilingheight;
            END_IF
            floor^.floordestheight := floor^.floordestheight - 8 * GVL_DoomC.FRACUNIT * BOOL_TO_DINT(floortype = GVL_DoomC.RAISE_FLOOR_CRUSH);
        10: // RAISE_FLOOR_TURBO
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED * 4;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindNextHighestFloor(sec, sec^.floorheight);
        4: // RAISE_FLOOR_TO_NEAREST
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindNextHighestFloor(sec, sec^.floorheight);
        7: // RAISE_FLOOR24
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := floor^.sector^.floorheight + 24 * GVL_DoomC.FRACUNIT;
        12: // RAISE_FLOOR512
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := floor^.sector^.floorheight + 512 * GVL_DoomC.FRACUNIT;
        8: // RAISE_FLOOR24_AND_CHANGE
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := floor^.sector^.floorheight + 24 * GVL_DoomC.FRACUNIT;
            sec^.floorpic := line^.frontsector^.floorpic;
            sec^.special := line^.frontsector^.special;
        5: // RAISE_TO_TEXTURE
            minsize := 2147483647;
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            i := 0;
            WHILE i < sec^.linecount DO
                IF GVL_Doom.fbSpecials.twoSided(secnum, i) <> 0 THEN
                    side := GVL_Doom.fbSpecials.getSide(secnum, i, 0);
                    IF INT_TO_DINT(side^.bottomtexture) >= 0 THEN
                        IF GVL_Doom.arTextureheight[INT_TO_DINT(side^.bottomtexture)] < minsize THEN
                            minsize := GVL_Doom.arTextureheight[INT_TO_DINT(side^.bottomtexture)];
                        END_IF
                    END_IF
                    side := GVL_Doom.fbSpecials.getSide(secnum, i, 1);
                    IF INT_TO_DINT(side^.bottomtexture) >= 0 THEN
                        IF GVL_Doom.arTextureheight[INT_TO_DINT(side^.bottomtexture)] < minsize THEN
                            minsize := GVL_Doom.arTextureheight[INT_TO_DINT(side^.bottomtexture)];
                        END_IF
                    END_IF
                END_IF
                i := i + 1;
            END_WHILE
            floor^.floordestheight := floor^.sector^.floorheight + minsize;
        6: // LOWER_AND_CHANGE
            floor^.direction := -1;
            floor^.sector := sec;
            floor^.speed := GVL_DoomC.FLOORSPEED;
            floor^.floordestheight := GVL_Doom.fbSpecials.P_FindLowestFloorSurrounding(sec);
            floor^.texture := sec^.floorpic;
            i := 0;
            WHILE i < sec^.linecount DO
                IF GVL_Doom.fbSpecials.twoSided(secnum, i) <> 0 THEN
                    pT1 := GVL_Doom.fbSpecials.getSide(secnum, i, 0);
                    IF pT1^.sector^.nIndex = secnum THEN
                        sec := GVL_Doom.fbSpecials.getSector(secnum, i, 1);
                        IF sec^.floorheight = floor^.floordestheight THEN
                            floor^.texture := sec^.floorpic;
                            floor^.newspecial := INT_TO_DINT(sec^.special);
                            EXIT;
                        END_IF
                    ELSE
                        sec := GVL_Doom.fbSpecials.getSector(secnum, i, 0);
                        IF sec^.floorheight = floor^.floordestheight THEN
                            floor^.texture := sec^.floorpic;
                            floor^.newspecial := INT_TO_DINT(sec^.special);
                            EXIT;
                        END_IF
                    END_IF
                END_IF
                i := i + 1;
            END_WHILE
    END_CASE
END_WHILE
EV_DoFloor := rtn;
''', "DINT"),
("method", "EV_BuildStairs", '''// BUILD A STAIRCASE!
METHOD EV_BuildStairs : DINT
VAR_INPUT
    line : POINTER TO line_t;
    kind : DINT;
END_VAR
VAR
    secnum : DINT;
    height : DINT;
    i : DINT;
    newsecnum : DINT;
    texture : DINT;
    ok : DINT;
    rtn : DINT;
    sec : POINTER TO sector_t;
    tsec : POINTER TO sector_t;
    floor : POINTER TO floormove_t;
    stairsize : DINT;
    speed : DINT;
END_VAR
''', '''stairsize := 0;
speed := 0;
secnum := -1;
rtn := 0;
WHILE TRUE DO
    secnum := GVL_Doom.fbSpecials.P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    sec := ADR(GVL_Doom.sectors[secnum]);
    // ALREADY MOVING?  IF SO, KEEP GOING...
    IF sec^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    // new floor thinker
    rtn := 1;
    GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(floormove_t)));
    floor := ADR(GVL_Doom.pTaken^);
    GVL_Doom.fbThinkers.P_AddThinker(ADR(floor^.thinker));
    sec^.specialdata := ADR(floor^);
    floor^.thinker.func := GVL_DoomC.F_T_MOVE_FLOOR;
    floor^.direction := 1;
    floor^.sector := sec;
    CASE kind OF
        0: // build8
            speed := GVL_DoomC.FLOORSPEED / 4;
            stairsize := 8 * GVL_DoomC.FRACUNIT;
        1: // turbo16
            speed := GVL_DoomC.FLOORSPEED * 4;
            stairsize := 16 * GVL_DoomC.FRACUNIT;
    END_CASE
    floor^.speed := speed;
    height := sec^.floorheight + stairsize;
    floor^.floordestheight := height;
    texture := INT_TO_DINT(sec^.floorpic);
    // Find next sector to raise
    // 1. Find 2-sided line with same sector side[0]
    // 2. Other side is the next sector to raise
    REPEAT
        ok := 0;
        i := 0;
        WHILE i < sec^.linecount DO
            IF (sec^.lines[i]^.flags AND GVL_DoomC.ML_TWOSIDED) = 0 THEN
                i := i + 1;
                CONTINUE;
            END_IF
            tsec := sec^.lines[i]^.frontsector;
            newsecnum := tsec^.nIndex;
            IF secnum <> newsecnum THEN
                i := i + 1;
                CONTINUE;
            END_IF
            tsec := sec^.lines[i]^.backsector;
            newsecnum := tsec^.nIndex;
            IF INT_TO_DINT(tsec^.floorpic) <> texture THEN
                i := i + 1;
                CONTINUE;
            END_IF
            height := height + stairsize;
            IF tsec^.specialdata <> 0 THEN
                i := i + 1;
                CONTINUE;
            END_IF
            sec := tsec;
            secnum := newsecnum;
            GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(floormove_t)));
            floor := ADR(GVL_Doom.pTaken^);
            GVL_Doom.fbThinkers.P_AddThinker(ADR(floor^.thinker));
            sec^.specialdata := ADR(floor^);
            floor^.thinker.func := GVL_DoomC.F_T_MOVE_FLOOR;
            floor^.direction := 1;
            floor^.sector := sec;
            floor^.speed := speed;
            floor^.floordestheight := height;
            ok := 1;
            EXIT;
            i := i + 1;
        END_WHILE
    UNTIL NOT (ok <> 0)
    END_REPEAT
END_WHILE
EV_BuildStairs := rtn;
''', "DINT"),
("fb", "FB_DoomGame", '''// The state of the game, new levels, players and demos.
// Translated from id Software's g_game.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomGame
''', '''
''', None),
("method", "G_DoReborn", '''METHOD G_DoReborn
VAR_INPUT
    playernum : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''IF NOT GVL_Doom.xNetgame THEN
    // reload the level from scratch
    GVL_Doom.gameaction := GVL_DoomC.GA_LOADLEVEL;
ELSE
    // respawn at the start
    // first dissasociate the corpse
    GVL_Doom.arPlayers[playernum].mo^.player := 0;
    // spawn at random spot if in death match
    IF GVL_Doom.deathmatch <> 0 THEN
        G_DeathMatchSpawnPlayer(playernum);
        RETURN;
    END_IF
    IF G_CheckSpot(playernum, ADR(GVL_Doom.arPlayerstarts[playernum])) THEN
        GVL_Doom.fbThings.P_SpawnPlayer(ADR(GVL_Doom.arPlayerstarts[playernum]));
        RETURN;
    END_IF
    // try to spawn at one of the other players spots
    FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
        IF G_CheckSpot(playernum, ADR(GVL_Doom.arPlayerstarts[i])) THEN
            // fake as other player
            GVL_Doom.arPlayerstarts[i].kind := DINT_TO_INT(playernum + 1);
            GVL_Doom.fbThings.P_SpawnPlayer(ADR(GVL_Doom.arPlayerstarts[i]));
            // restore
            GVL_Doom.arPlayerstarts[i].kind := DINT_TO_INT(i + 1);
            RETURN;
        END_IF
    END_FOR
    // he's going to be inside something.  Too bad.
    GVL_Doom.fbThings.P_SpawnPlayer(ADR(GVL_Doom.arPlayerstarts[playernum]));
END_IF
''', None),
("method", "G_ExitLevel", '''METHOD G_ExitLevel
''', '''GVL_Doom.xSecretexit := FALSE;
GVL_Doom.gameaction := GVL_DoomC.GA_COMPLETED;
''', None),
("method", "G_SecretExitLevel", '''// Here's for the german edition.
METHOD G_SecretExitLevel
''', '''// IF NO WOLF3D LEVELS, NO SECRET EXIT!
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL AND_THEN GVL_Doom.fbFiles.W_CheckNumForName('map31') < 0 THEN
    GVL_Doom.xSecretexit := FALSE;
ELSE
    GVL_Doom.xSecretexit := TRUE;
END_IF
GVL_Doom.gameaction := GVL_DoomC.GA_COMPLETED;
''', None),
("method", "G_WorldDone", '''METHOD G_WorldDone
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_WORLDDONE;
IF GVL_Doom.xSecretexit THEN
    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].xDidsecret := TRUE;
END_IF
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    CASE GVL_Doom.gamemap OF
        15, 31:
            IF NOT GVL_Doom.xSecretexit THEN
                ;
            END_IF
            GVL_Doom.fbFinale.F_StartFinale();
        6, 11, 20, 30:
            GVL_Doom.fbFinale.F_StartFinale();
    END_CASE
END_IF
''', None),
("method", "G_DoWorldDone", '''METHOD G_DoWorldDone
''', '''GVL_Doom.gamestate := GVL_DoomC.GS_LEVEL;
GVL_Doom.gamemap := GVL_Doom.wminfo.next + 1;
G_DoLoadLevel();
GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
GVL_Doom.stLink.nViewActive := 1;
''', None),
("method", "G_DeferedInitNew", '''METHOD G_DeferedInitNew
VAR_INPUT
    skill : DINT;
    episode : DINT;
    map : DINT;
END_VAR
''', '''GVL_Doom.d_skill := skill;
GVL_Doom.d_episode := episode;
GVL_Doom.d_map := map;
GVL_Doom.gameaction := GVL_DoomC.GA_NEWGAME;
''', None),
("method", "G_DoNewGame", '''METHOD G_DoNewGame
''', '''GVL_Doom.xDemoplayback := FALSE;
GVL_Doom.xNetdemo := FALSE;
GVL_Doom.xNetgame := FALSE;
GVL_Doom.deathmatch := 0;
GVL_Doom.arxPlayeringame[3] := FALSE;
GVL_Doom.arxPlayeringame[2] := GVL_Doom.arxPlayeringame[3];
GVL_Doom.arxPlayeringame[1] := GVL_Doom.arxPlayeringame[2];
GVL_Doom.xRespawnparm := FALSE;
GVL_Doom.xFastparm := FALSE;
GVL_Doom.xNomonsters := FALSE;
GVL_Doom.consoleplayer := 0;
G_InitNew(GVL_Doom.d_skill, GVL_Doom.d_episode, GVL_Doom.d_map);
GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
''', None),
("method", "G_InitNew", '''METHOD G_InitNew
VAR_INPUT
    skill : DINT;
    episode : DINT;
    map : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''IF GVL_Doom.xPaused THEN
    GVL_Doom.xPaused := FALSE;
    GVL_Doom.fbSounds.S_ResumeSound();
END_IF
IF skill > GVL_DoomC.SK_NIGHTMARE THEN
    skill := GVL_DoomC.SK_NIGHTMARE;
END_IF
IF GVL_Doom.gameversion >= GVL_DoomC.EXE_ULTIMATE THEN
    IF episode = 0 THEN
        episode := 4;
    END_IF
ELSE
    IF episode < 1 THEN
        episode := 1;
    END_IF
    IF episode > 3 THEN
        episode := 3;
    END_IF
END_IF
IF episode > 1 AND_THEN GVL_Doom.gamemode = GVL_DoomC.SHAREWARE THEN
    episode := 1;
END_IF
IF map < 1 THEN
    map := 1;
END_IF
IF map > 9 AND_THEN GVL_Doom.gamemode <> GVL_DoomC.COMMERCIAL THEN
    map := 9;
END_IF
GVL_Doom.fbDice.M_ClearRandom();
IF skill = GVL_DoomC.SK_NIGHTMARE OR_ELSE GVL_Doom.xRespawnparm THEN
    GVL_Doom.xRespawnmonsters := TRUE;
ELSE
    GVL_Doom.xRespawnmonsters := FALSE;
END_IF
IF GVL_Doom.xFastparm OR_ELSE (skill = GVL_DoomC.SK_NIGHTMARE AND_THEN GVL_Doom.gameskill <> GVL_DoomC.SK_NIGHTMARE) THEN
    FOR i := GVL_DoomC.S_SARG_RUN1 TO GVL_DoomC.S_SARG_PAIN2 DO
        GVL_Doom.arStates[i].tics := GVL_Doom.arStates[i].tics / 2;
    END_FOR
    GVL_Doom.arMobjinfo[GVL_DoomC.MT_BRUISERSHOT].speed := 20 * GVL_DoomC.FRACUNIT;
    GVL_Doom.arMobjinfo[GVL_DoomC.MT_HEADSHOT].speed := 20 * GVL_DoomC.FRACUNIT;
    GVL_Doom.arMobjinfo[GVL_DoomC.MT_TROOPSHOT].speed := 20 * GVL_DoomC.FRACUNIT;
ELSIF skill <> GVL_DoomC.SK_NIGHTMARE AND_THEN GVL_Doom.gameskill = GVL_DoomC.SK_NIGHTMARE THEN
    FOR i := GVL_DoomC.S_SARG_RUN1 TO GVL_DoomC.S_SARG_PAIN2 DO
        GVL_Doom.arStates[i].tics := GVL_Doom.arStates[i].tics * 2;
    END_FOR
    GVL_Doom.arMobjinfo[GVL_DoomC.MT_BRUISERSHOT].speed := 15 * GVL_DoomC.FRACUNIT;
    GVL_Doom.arMobjinfo[GVL_DoomC.MT_HEADSHOT].speed := 10 * GVL_DoomC.FRACUNIT;
    GVL_Doom.arMobjinfo[GVL_DoomC.MT_TROOPSHOT].speed := 10 * GVL_DoomC.FRACUNIT;
END_IF
// force players to be initialized upon first level load
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    GVL_Doom.arPlayers[i].playerstate := GVL_DoomC.PST_REBORN;
END_FOR
// will be set false if a demo
GVL_Doom.xUsergame := TRUE;
GVL_Doom.xPaused := FALSE;
GVL_Doom.xDemoplayback := FALSE;
GVL_Doom.stLink.nMapActive := 0;
GVL_Doom.stLink.nViewActive := 1;
GVL_Doom.gameepisode := episode;
GVL_Doom.gamemap := map;
GVL_Doom.gameskill := skill;
GVL_Doom.stLink.nViewActive := 1;
G_SetSky();
G_DoLoadLevel();
''', None),
("method", "G_ReadDemoTiccmd", '''// DEMO RECORDING
METHOD G_ReadDemoTiccmd
VAR_INPUT
    cmd : POINTER TO ticcmd_t;
END_VAR
VAR
    pT1 : POINTER TO BYTE;
    pT2 : POINTER TO BYTE;
    pT3 : POINTER TO BYTE;
    pT4 : POINTER TO BYTE;
    pT5 : POINTER TO BYTE;
    pT6 : POINTER TO BYTE;
END_VAR
''', '''IF BYTE_TO_DINT(GVL_Doom.demo_p^) = GVL_DoomC.DEMOMARKER THEN
    // end of demo data stream
    G_CheckDemoStatus();
    RETURN;
END_IF
pT1 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
cmd^.forwardmove := DINT_TO_SINT(BYTE_TO_DINT(pT1^));
pT2 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
cmd^.sidemove := DINT_TO_SINT(BYTE_TO_DINT(pT2^));
// If this is a longtics demo, read back in higher resolution
IF GVL_Doom.xLongtics THEN
    pT3 := GVL_Doom.demo_p;
    GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
    cmd^.angleturn := DINT_TO_INT(BYTE_TO_DINT(pT3^));
    pT4 := GVL_Doom.demo_p;
    GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
    cmd^.angleturn := DINT_TO_INT(INT_TO_DINT(cmd^.angleturn) + BYTE_TO_DINT(pT4^) * 256);
ELSE
    pT5 := GVL_Doom.demo_p;
    GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
    cmd^.angleturn := DINT_TO_INT(BYTE_TO_DINT(pT5^) * 256);
END_IF
pT6 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
cmd^.buttons := BYTE_TO_DWORD(pT6^);
''', None),
("method", "G_DeferedPlayDemo", '''METHOD G_DeferedPlayDemo
VAR_INPUT
    name : STRING(80);
END_VAR
''', '''GVL_Doom.defdemoname := name;
GVL_Doom.gameaction := GVL_DoomC.GA_PLAYDEMO;
''', None),
("method", "G_FirstWeaponKey", '''// G_BuildTiccmd
// Builds a ticcmd from the keys that are held down
METHOD G_FirstWeaponKey : DINT
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO 7 DO
    IF GVL_Doom.arxGamekeydown[49 + i] THEN
        G_FirstWeaponKey := i;
        RETURN;
    END_IF
END_FOR
G_FirstWeaponKey := -1;
''', "DINT"),
("method", "G_BuildTiccmd", '''METHOD G_BuildTiccmd
VAR_INPUT
    cmd : POINTER TO ticcmd_t;
END_VAR
VAR
    i : DINT;
    speed : DINT;
    tspeed : DINT;
    forward : DINT;
    side : DINT;
END_VAR
''', '''speed := BOOL_TO_DINT(GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_RSHIFT]);
side := 0;
forward := side;
// use two stage accelerative turning
// on the keyboard and joystick
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_RIGHTARROW] OR_ELSE GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_LEFTARROW] THEN
    GVL_Doom.turnheld := GVL_Doom.turnheld + 1;
ELSE
    GVL_Doom.turnheld := 0;
END_IF
IF GVL_Doom.turnheld < GVL_DoomC.SLOWTURNTICS THEN
    // slow turn
    tspeed := 2;
ELSE
    tspeed := speed;
END_IF
// let movement keys cancel each other out
cmd^.angleturn := 0;
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_RALT] THEN
    IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_RIGHTARROW] THEN
        side := side + GVL_Doom.arSidemove[speed];
    END_IF
    IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_LEFTARROW] THEN
        side := side - GVL_Doom.arSidemove[speed];
    END_IF
ELSE
    IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_RIGHTARROW] THEN
        cmd^.angleturn := DINT_TO_INT(INT_TO_DINT(cmd^.angleturn) - GVL_Doom.arAngleturn[tspeed]);
    END_IF
    IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_LEFTARROW] THEN
        cmd^.angleturn := DINT_TO_INT(INT_TO_DINT(cmd^.angleturn) + GVL_Doom.arAngleturn[tspeed]);
    END_IF
END_IF
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_UPARROW] THEN
    forward := forward + GVL_Doom.arForwardmove[speed];
END_IF
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_DOWNARROW] THEN
    forward := forward - GVL_Doom.arForwardmove[speed];
END_IF
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_STRAFE_L] THEN
    side := side - GVL_Doom.arSidemove[speed];
END_IF
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_STRAFE_R] THEN
    side := side + GVL_Doom.arSidemove[speed];
END_IF
// buttons
cmd^.buttons := 0;
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_FIRE] THEN
    cmd^.buttons := cmd^.buttons OR GVL_DoomC.BT_ATTACK;
END_IF
IF GVL_Doom.arxGamekeydown[GVL_DoomC.KEY_USE] THEN
    cmd^.buttons := cmd^.buttons OR GVL_DoomC.BT_USE;
END_IF
// Check weapon keys.
i := G_FirstWeaponKey();
IF i >= 0 THEN
    cmd^.buttons := cmd^.buttons OR GVL_DoomC.BT_CHANGE;
    cmd^.buttons := cmd^.buttons OR DINT_TO_DWORD(i * 8);
END_IF
cmd^.forwardmove := DINT_TO_SINT(forward);
cmd^.sidemove := DINT_TO_SINT(side);
// special buttons
IF GVL_Doom.xSendpause THEN
    GVL_Doom.xSendpause := FALSE;
    cmd^.buttons := GVL_DoomC.BT_SPECIAL OR GVL_DoomC.BTS_PAUSE;
END_IF
IF GVL_Doom.xSendsave THEN
    GVL_Doom.xSendsave := FALSE;
    cmd^.buttons := GVL_DoomC.BT_SPECIAL OR GVL_DoomC.BTS_SAVEGAME OR DINT_TO_DWORD(GVL_Doom.savegameslot * 4);
END_IF
''', None),
("method", "G_DoLoadLevel", '''METHOD G_DoLoadLevel
VAR
    i : DINT;
    j : DINT;
END_VAR
''', '''// the id Anthology version of doom2.exe for Final Doom.
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL AND_THEN (GVL_Doom.gameversion = GVL_DoomC.EXE_FINAL2 OR_ELSE GVL_Doom.gameversion = GVL_DoomC.EXE_CHEX) THEN
    IF GVL_Doom.gamemap < 12 THEN
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY1');
    ELSIF GVL_Doom.gamemap < 21 THEN
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY2');
    ELSE
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY3');
    END_IF
END_IF
// for time calculation
GVL_Doom.levelstarttic := GVL_Doom.gametic;
IF GVL_Doom.wipegamestate = GVL_DoomC.GS_LEVEL THEN
    // force a wipe
    GVL_Doom.wipegamestate := -1;
END_IF
GVL_Doom.gamestate := GVL_DoomC.GS_LEVEL;
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] AND_THEN GVL_Doom.arPlayers[i].playerstate = GVL_DoomC.PST_DEAD THEN
        GVL_Doom.arPlayers[i].playerstate := GVL_DoomC.PST_REBORN;
    END_IF
    FOR j := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
        GVL_Doom.arPlayers[i].arFrags[j] := 0;
    END_FOR
END_FOR
GVL_Doom.fbLevel.P_SetupLevel(GVL_Doom.gameepisode, GVL_Doom.gamemap, 0, GVL_Doom.gameskill);
// view the guy you are playing
GVL_Doom.displayplayer := GVL_Doom.consoleplayer;
GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
// clear cmd building stuff
FOR i := 0 TO GVL_DoomC.NUMKEYS - 1 DO
    GVL_Doom.arxGamekeydown[i] := FALSE;
END_FOR
GVL_Doom.xSendpause := FALSE;
GVL_Doom.xSendsave := FALSE;
GVL_Doom.xPaused := FALSE;
''', None),
("method", "G_Responder", '''// Get info needed to make ticcmd_ts for the players.
METHOD G_Responder : BOOL
VAR_INPUT
    ev : POINTER TO event_t;
END_VAR
''', '''IF GVL_Doom.gamestate = GVL_DoomC.GS_LEVEL THEN
    IF GVL_Doom.fbCheats.ST_Responder(ev) THEN
        // status window ate it
        G_Responder := TRUE;
        RETURN;
    END_IF
END_IF
IF GVL_Doom.gamestate = GVL_DoomC.GS_FINALE THEN
    IF GVL_Doom.fbFinale.F_Responder(ev) THEN
        // finale ate the event
        G_Responder := TRUE;
        RETURN;
    END_IF
END_IF
CASE ev^.kind OF
    0: // EV_KEYDOWN
        IF ev^.data1 = GVL_DoomC.KEY_PAUSE THEN
            GVL_Doom.xSendpause := TRUE;
        ELSIF ev^.data1 < GVL_DoomC.NUMKEYS THEN
            GVL_Doom.arxGamekeydown[ev^.data1] := TRUE;
        END_IF
        // eat key down events
        G_Responder := TRUE;
        RETURN;
    1: // EV_KEYUP
        IF ev^.data1 < GVL_DoomC.NUMKEYS THEN
            GVL_Doom.arxGamekeydown[ev^.data1] := FALSE;
        END_IF
        // always let key up events filter down
        G_Responder := FALSE;
        RETURN;
END_CASE
G_Responder := FALSE;
''', "BOOL"),
("method", "G_Ticker", '''// Make ticcmd_ts for the players.
METHOD G_Ticker
VAR
    i : DINT;
END_VAR
''', '''// do player reborns if needed
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] AND_THEN GVL_Doom.arPlayers[i].playerstate = GVL_DoomC.PST_REBORN THEN
        G_DoReborn(i);
    END_IF
END_FOR
// do things to change the game state
WHILE GVL_Doom.gameaction <> GVL_DoomC.GA_NOTHING DO
    CASE GVL_Doom.gameaction OF
        1: // GA_LOADLEVEL
            G_DoLoadLevel();
        2: // GA_NEWGAME
            G_DoNewGame();
        3: // GA_LOADGAME
            GVL_Doom.fbSaves.G_DoLoadGame();
        4: // GA_SAVEGAME
            GVL_Doom.fbSaves.G_DoSaveGame();
        5: // GA_PLAYDEMO
            G_DoPlayDemo();
        6: // GA_COMPLETED
            G_DoCompleted();
        7: // GA_VICTORY
            GVL_Doom.fbFinale.F_StartFinale();
        8: // GA_WORLDDONE
            G_DoWorldDone();
    ELSE
        GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
    END_CASE
END_WHILE
// get commands
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] THEN
        GVL_Doom.arPlayers[i].cmd := GVL_Doom.arNetcmds[i];
        IF GVL_Doom.xDemoplayback THEN
            G_ReadDemoTiccmd(ADR(GVL_Doom.arPlayers[i].cmd));
        END_IF
        // check for turbo cheats
        // check ~ 4 seconds whether to display the turbo message.
        // store if the turbo threshold was exceeded in any tics
        // over the past 4 seconds.  offset the checking period
        // for each player so messages are not displayed at the
        // same time.
        IF SINT_TO_DINT(GVL_Doom.arPlayers[i].cmd.forwardmove) > GVL_DoomC.TURBOTHRESHOLD THEN
            GVL_Doom.arxTurbodetected[i] := TRUE;
        END_IF
        IF GVL_Doom.gametic MOD 32 = 0 AND_THEN DoomShr(GVL_Doom.gametic, 5) MOD GVL_DoomC.MAXPLAYERS = i AND_THEN GVL_Doom.arxTurbodetected[i] THEN
            CASE i OF
                0:
                    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'Green:  is turbo!';
                1:
                    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'Indigo:  is turbo!';
                2:
                    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'Brown:  is turbo!';
                3:
                    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'Red:  is turbo!';
            END_CASE
            GVL_Doom.arxTurbodetected[i] := FALSE;
        END_IF
    END_IF
END_FOR
// check for special buttons
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] AND_THEN (GVL_Doom.arPlayers[i].cmd.buttons AND GVL_DoomC.BT_SPECIAL) <> 0 AND_THEN (GVL_Doom.arPlayers[i].cmd.buttons AND GVL_DoomC.BT_SPECIALMASK) = GVL_DoomC.BTS_PAUSE THEN
        GVL_Doom.xPaused := NOT GVL_Doom.xPaused;
        IF GVL_Doom.xPaused THEN
            GVL_Doom.fbSounds.S_PauseSound();
        ELSE
            GVL_Doom.fbSounds.S_ResumeSound();
        END_IF
    END_IF
    IF GVL_Doom.arxPlayeringame[i] AND_THEN (GVL_Doom.arPlayers[i].cmd.buttons AND GVL_DoomC.BT_SPECIAL) <> 0 AND_THEN (GVL_Doom.arPlayers[i].cmd.buttons AND GVL_DoomC.BT_SPECIALMASK) = GVL_DoomC.BTS_SAVEGAME THEN
        GVL_Doom.savegameslot := DWORD_TO_DINT(SHR(GVL_Doom.arPlayers[i].cmd.buttons AND GVL_DoomC.BTS_SAVEMASK, GVL_DoomC.BTS_SAVESHIFT));
        GVL_Doom.gameaction := GVL_DoomC.GA_SAVEGAME;
    END_IF
END_FOR
// do main actions
CASE GVL_Doom.gamestate OF
    0: // GS_LEVEL
        GVL_Doom.fbThinkers.P_Ticker();
    1: // GS_INTERMISSION
        WI_Ticker();
    2: // GS_FINALE
        GVL_Doom.fbFinale.F_Ticker();
    3: // GS_DEMOSCREEN
        GVL_Doom.fbTitle.D_PageTicker();
END_CASE
''', None),
("method", "WI_Ticker", '''// The score: a new press of fire or use makes it go faster
METHOD WI_Ticker
VAR
    xFire : BOOL;
    xUse : BOOL;
END_VAR
''', '''xFire := (GVL_Doom.arPlayers[GVL_Doom.consoleplayer].cmd.buttons AND GVL_DoomC.BT_ATTACK) <> 0;
xUse := (GVL_Doom.arPlayers[GVL_Doom.consoleplayer].cmd.buttons AND GVL_DoomC.BT_USE) <> 0;
GVL_Doom.scorepressed := BOOL_TO_DINT((xFire AND_THEN GVL_Doom.arPlayers[GVL_Doom.consoleplayer].attackdown = 0) OR_ELSE (xUse AND_THEN GVL_Doom.arPlayers[GVL_Doom.consoleplayer].usedown = 0));
GVL_Doom.arPlayers[GVL_Doom.consoleplayer].attackdown := BOOL_TO_DINT(xFire);
GVL_Doom.arPlayers[GVL_Doom.consoleplayer].usedown := BOOL_TO_DINT(xUse);
''', None),
("method", "G_PlayerFinishLevel", '''// Can when a player completes a level.
METHOD G_PlayerFinishLevel
VAR_INPUT
    player : DINT;
END_VAR
VAR
    p : POINTER TO player_t;
    i : DINT;
END_VAR
''', '''p := ADR(GVL_Doom.arPlayers[player]);
FOR i := 0 TO GVL_DoomC.NUMPOWERS - 1 DO
    p^.arPowers[i] := 0;
END_FOR
FOR i := 0 TO GVL_DoomC.NUMCARDS - 1 DO
    p^.arxCards[i] := FALSE;
END_FOR
// cancel invisibility
p^.mo^.flags := p^.mo^.flags AND NOT GVL_DoomC.MF_SHADOW;
// cancel gun flashes
p^.extralight := 0;
// cancel ir gogles
p^.fixedcolormap := 0;
// no palette changes
p^.damagecount := 0;
p^.bonuscount := 0;
''', None),
("method", "G_PlayerReborn", '''// Called after a player dies
// almost everything is cleared and initialized
METHOD G_PlayerReborn
VAR_INPUT
    player : DINT;
END_VAR
VAR
    p : POINTER TO player_t;
    i : DINT;
END_VAR
''', '''// frags, killcount, itemcount and secretcount stay
p := ADR(GVL_Doom.arPlayers[player]);
p^.mo := 0;
p^.viewz := 0;
p^.viewheight := 0;
p^.deltaviewheight := 0;
p^.bob := 0;
p^.armorpoints := 0;
p^.armortype := 0;
p^.xBackpack := FALSE;
p^.refire := 0;
p^.message := '';
p^.damagecount := 0;
p^.bonuscount := 0;
p^.attacker := 0;
p^.extralight := 0;
p^.fixedcolormap := 0;
p^.colormap := 0;
p^.xDidsecret := FALSE;
p^.cheats := 0;
p^.cmd.forwardmove := 0;
p^.cmd.sidemove := 0;
p^.cmd.angleturn := 0;
p^.cmd.buttons := 0;
FOR i := 0 TO GVL_DoomC.NUMPSPRITES - 1 DO
    p^.arPsprites[i].state := 0;
    p^.arPsprites[i].tics := 0;
    p^.arPsprites[i].sx := 0;
    p^.arPsprites[i].sy := 0;
END_FOR
FOR i := 0 TO GVL_DoomC.NUMPOWERS - 1 DO
    p^.arPowers[i] := 0;
END_FOR
FOR i := 0 TO GVL_DoomC.NUMCARDS - 1 DO
    p^.arxCards[i] := FALSE;
END_FOR
FOR i := 0 TO GVL_DoomC.NUMWEAPONS - 1 DO
    p^.arxWeaponowned[i] := FALSE;
END_FOR
FOR i := 0 TO GVL_DoomC.NUMAMMO - 1 DO
    p^.arAmmo[i] := 0;
END_FOR
// don't do anything immediately
p^.attackdown := 1;
p^.usedown := p^.attackdown;
p^.playerstate := GVL_DoomC.PST_LIVE;
// Use dehacked value
p^.health := GVL_DoomC.DEH_INITIAL_HEALTH;
p^.pendingweapon := GVL_DoomC.WP_PISTOL;
p^.readyweapon := p^.pendingweapon;
p^.arxWeaponowned[GVL_DoomC.WP_FIST] := TRUE;
p^.arxWeaponowned[GVL_DoomC.WP_PISTOL] := TRUE;
p^.arAmmo[GVL_DoomC.AM_CLIP] := GVL_DoomC.DEH_INITIAL_BULLETS;
FOR i := 0 TO GVL_DoomC.NUMAMMO - 1 DO
    p^.arMaxammo[i] := GVL_Doom.arMaxammo[i];
END_FOR
''', None),
("method", "G_CheckSpot", '''METHOD G_CheckSpot : BOOL
VAR_INPUT
    playernum : DINT;
    mthing : POINTER TO mapthing_t;
END_VAR
VAR
    x : DINT;
    y : DINT;
    xa : DINT;
    ya : DINT;
    ss : POINTER TO subsector_t;
    mo : POINTER TO mobj_t;
    i : DINT;
    an : DINT;
END_VAR
''', '''IF GVL_Doom.arPlayers[playernum].mo = 0 THEN
    // first spawn of level, before corpses
    FOR i := 0 TO playernum - 1 DO
        IF GVL_Doom.arPlayers[i].mo^.x = INT_TO_DINT(mthing^.x) * GVL_DoomC.FRACUNIT AND_THEN GVL_Doom.arPlayers[i].mo^.y = INT_TO_DINT(mthing^.y) * GVL_DoomC.FRACUNIT THEN
            G_CheckSpot := FALSE;
            RETURN;
        END_IF
    END_FOR
    G_CheckSpot := TRUE;
    RETURN;
END_IF
x := INT_TO_DINT(mthing^.x) * GVL_DoomC.FRACUNIT;
y := INT_TO_DINT(mthing^.y) * GVL_DoomC.FRACUNIT;
IF NOT GVL_Doom.fbMoves.P_CheckPosition(GVL_Doom.arPlayers[playernum].mo, x, y) THEN
    G_CheckSpot := FALSE;
    RETURN;
END_IF
// flush an old corpse if needed
IF GVL_Doom.bodyqueslot >= GVL_DoomC.BODYQUESIZE THEN
    GVL_Doom.fbThings.P_RemoveMobj(GVL_Doom.arBodyque[GVL_Doom.bodyqueslot MOD GVL_DoomC.BODYQUESIZE]);
END_IF
GVL_Doom.arBodyque[GVL_Doom.bodyqueslot MOD GVL_DoomC.BODYQUESIZE] := GVL_Doom.arPlayers[playernum].mo;
GVL_Doom.bodyqueslot := GVL_Doom.bodyqueslot + 1;
// spawn a teleport fog
ss := GVL_Doom.fbGeometry.R_PointInSubsector(x, y);
// 'an' can be a signed value in the DOS version. This means that
// we get a negative index and the lookups into finecosine/finesine
// end up dereferencing values in finetangent[].
// A player spawning on a deathmatch start facing directly west spawns
// This code is imported from PrBoom+.
an := 1024 * (INT_TO_DINT(mthing^.angle) / 45);
CASE an OF
    4096:
        // -4096:
        // finecosine[-4096]
        xa := GVL_Doom.arFinetangent[2048];
        // finesine[-4096]
        ya := GVL_Doom.arFinetangent[0];
    5120:
        // -3072:
        // finecosine[-3072]
        xa := GVL_Doom.arFinetangent[3072];
        // finesine[-3072]
        ya := GVL_Doom.arFinetangent[1024];
    6144:
        // -2048:
        // finecosine[-2048]
        xa := GVL_Doom.arFinesine[0];
        // finesine[-2048]
        ya := GVL_Doom.arFinetangent[2048];
    7168:
        // -1024:
        // finecosine[-1024]
        xa := GVL_Doom.arFinesine[1024];
        // finesine[-1024]
        ya := GVL_Doom.arFinetangent[3072];
    0, 1024, 2048, 3072:
        xa := GVL_Doom.arFinesine[2048 + an];
        ya := GVL_Doom.arFinesine[an];
ELSE
    GVL_Doom.sError := 'G_CheckSpot: unexpected angle';
    RETURN;
END_CASE
mo := GVL_Doom.fbThings.P_SpawnMobj(x + 20 * xa, y + 20 * ya, ss^.sector^.floorheight, GVL_DoomC.MT_TFOG);
// don't start sound on first frame
IF GVL_Doom.arPlayers[GVL_Doom.consoleplayer].viewz <> 1 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_TELEPT);
END_IF
G_CheckSpot := TRUE;
''', "BOOL"),
("method", "G_DeathMatchSpawnPlayer", '''// Spawns a player at one of the random death match spots
// called at level load and each death
METHOD G_DeathMatchSpawnPlayer
VAR_INPUT
    playernum : DINT;
END_VAR
VAR
    i : DINT;
    j : DINT;
END_VAR
''', '''IF GVL_Doom.numdeathmatchstarts < 4 THEN
    GVL_Doom.sError := 'Less than 4 deathmatch spots';
    RETURN;
END_IF
FOR j := 0 TO 19 DO
    i := GVL_Doom.fbDice.P_Random() MOD GVL_Doom.numdeathmatchstarts;
    IF G_CheckSpot(playernum, ADR(GVL_Doom.arDeathmatchstarts[i])) THEN
        GVL_Doom.arDeathmatchstarts[i].kind := DINT_TO_INT(playernum + 1);
        GVL_Doom.fbThings.P_SpawnPlayer(ADR(GVL_Doom.arDeathmatchstarts[i]));
        RETURN;
    END_IF
END_FOR
// no good spot, so the player will probably get stuck
GVL_Doom.fbThings.P_SpawnPlayer(ADR(GVL_Doom.arPlayerstarts[playernum]));
''', None),
("method", "G_DoCompleted", '''METHOD G_DoCompleted
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] THEN
        // take away cards and stuff
        G_PlayerFinishLevel(i);
    END_IF
END_FOR
GVL_Doom.stLink.nMapActive := 0;
IF GVL_Doom.gamemode <> GVL_DoomC.COMMERCIAL THEN
    // Chex Quest ends after 5 levels, rather than 8.
    IF GVL_Doom.gameversion = GVL_DoomC.EXE_CHEX AND_THEN GVL_Doom.gamemap = 5 THEN
        GVL_Doom.gameaction := GVL_DoomC.GA_VICTORY;
        RETURN;
    END_IF
    IF GVL_Doom.gamemap = 8 THEN
        // victory
        GVL_Doom.gameaction := GVL_DoomC.GA_VICTORY;
        RETURN;
    END_IF
    IF GVL_Doom.gamemap = 9 THEN
        // exit secret level
        FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
            GVL_Doom.arPlayers[i].xDidsecret := TRUE;
        END_FOR
    END_IF
END_IF
GVL_Doom.wminfo.xDidsecret := GVL_Doom.arPlayers[GVL_Doom.consoleplayer].xDidsecret;
GVL_Doom.wminfo.epsd := GVL_Doom.gameepisode - 1;
GVL_Doom.wminfo.last := GVL_Doom.gamemap - 1;
// wminfo.next is 0 biased, unlike gamemap
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    IF GVL_Doom.xSecretexit THEN
        CASE GVL_Doom.gamemap OF
            15:
                GVL_Doom.wminfo.next := 30;
            31:
                GVL_Doom.wminfo.next := 31;
        END_CASE
    ELSE
        CASE GVL_Doom.gamemap OF
            31, 32:
                GVL_Doom.wminfo.next := 15;
        ELSE
            GVL_Doom.wminfo.next := GVL_Doom.gamemap;
        END_CASE
    END_IF
ELSE
    IF GVL_Doom.xSecretexit THEN
        // go to secret level
        GVL_Doom.wminfo.next := 8;
    ELSIF GVL_Doom.gamemap = 9 THEN
        // returning from secret level
        CASE GVL_Doom.gameepisode OF
            1:
                GVL_Doom.wminfo.next := 3;
            2:
                GVL_Doom.wminfo.next := 5;
            3:
                GVL_Doom.wminfo.next := 6;
            4:
                GVL_Doom.wminfo.next := 2;
        END_CASE
    ELSE
        // go to next level
        GVL_Doom.wminfo.next := GVL_Doom.gamemap;
    END_IF
END_IF
GVL_Doom.wminfo.maxkills := GVL_Doom.totalkills;
GVL_Doom.wminfo.maxitems := GVL_Doom.totalitems;
GVL_Doom.wminfo.maxsecret := GVL_Doom.totalsecret;
// Set par time. Doom episode 4 doesn't have a par time, so this
// overflows into the cpars array. It's necessary to emulate this
// for statcheck regression testing.
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    GVL_Doom.wminfo.partime := GVL_DoomC.TICRATE * GVL_Doom.arCpars[GVL_Doom.gamemap - 1];
ELSIF GVL_Doom.gameepisode < 4 THEN
    GVL_Doom.wminfo.partime := GVL_DoomC.TICRATE * GVL_Doom.arPars[GVL_Doom.gameepisode * 10 + GVL_Doom.gamemap];
ELSE
    GVL_Doom.wminfo.partime := GVL_DoomC.TICRATE * GVL_Doom.arCpars[GVL_Doom.gamemap];
END_IF
GVL_Doom.wminfo.pnum := GVL_Doom.consoleplayer;
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    GVL_Doom.wminfo.arPlyr[i].xIn := GVL_Doom.arxPlayeringame[i];
    GVL_Doom.wminfo.arPlyr[i].skills := GVL_Doom.arPlayers[i].killcount;
    GVL_Doom.wminfo.arPlyr[i].sitems := GVL_Doom.arPlayers[i].itemcount;
    GVL_Doom.wminfo.arPlyr[i].ssecret := GVL_Doom.arPlayers[i].secretcount;
    GVL_Doom.wminfo.arPlyr[i].stime := GVL_Doom.leveltime;
END_FOR
GVL_Doom.gamestate := GVL_DoomC.GS_INTERMISSION;
GVL_Doom.stLink.nViewActive := 0;
GVL_Doom.stLink.nMapActive := 0;
WI_Start(ADR(GVL_Doom.wminfo));
''', None),
("method", "G_SetSky", '''// Which sky belongs to this level?
METHOD G_SetSky
''', '''// Note: This IS broken, but it is how Vanilla Doom behaves.
// See http://doomwiki.org/wiki/Sky_never_changes_in_Doom_II.
// Because we set the sky here at the start of a game, not at the
// start of a level, the sky texture never changes unless we
// restore from a saved game.  This was fixed before the Doom
// source release, but this IS the way Vanilla DOS Doom behaves.
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    IF GVL_Doom.gamemap < 12 THEN
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY1');
    ELSIF GVL_Doom.gamemap < 21 THEN
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY2');
    ELSE
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY3');
    END_IF
ELSE
    CASE GVL_Doom.gameepisode OF
        2:
            GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY2');
        3:
            GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY3');
        4:
            // Special Edition sky
            GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY4');
    ELSE
        GVL_Doom.skytexture := GVL_Doom.fbFiles.R_TextureNumForName('SKY1');
    END_CASE
END_IF
''', None),
("method", "G_DoPlayDemo", '''METHOD G_DoPlayDemo
VAR
    skill : DINT;
    i : DINT;
    episode : DINT;
    map : DINT;
    demoversion : DINT;
    pT1 : POINTER TO BYTE;
    pT2 : POINTER TO BYTE;
    pT3 : POINTER TO BYTE;
    pT4 : POINTER TO BYTE;
    pT5 : POINTER TO BYTE;
    pT6 : POINTER TO BYTE;
    pT7 : POINTER TO BYTE;
    pT8 : POINTER TO BYTE;
    pT9 : POINTER TO BYTE;
    pT10 : POINTER TO BYTE;
END_VAR
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
IF GVL_Doom.fbFiles.W_CheckNumForName(GVL_Doom.defdemoname) < 0 THEN
    // this WAD does not have it
    GVL_Doom.fbTitle.D_AdvanceDemo();
    RETURN;
END_IF
GVL_Doom.demo_p := GVL_Doom.fbFiles.W_LumpData(GVL_Doom.fbFiles.W_CheckNumForName(GVL_Doom.defdemoname));
pT1 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
demoversion := BYTE_TO_DINT(pT1^);
GVL_Doom.xLongtics := demoversion = GVL_DoomC.DOOM_191_VERSION;
pT2 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
skill := BYTE_TO_DINT(pT2^);
pT3 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
episode := BYTE_TO_DINT(pT3^);
pT4 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
map := BYTE_TO_DINT(pT4^);
pT5 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
GVL_Doom.deathmatch := BYTE_TO_DINT(pT5^);
pT6 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
GVL_Doom.xRespawnparm := pT6^ <> 0;
pT7 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
GVL_Doom.xFastparm := pT7^ <> 0;
pT8 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
GVL_Doom.xNomonsters := pT8^ <> 0;
pT9 := GVL_Doom.demo_p;
GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
GVL_Doom.consoleplayer := BYTE_TO_DINT(pT9^);
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    pT10 := GVL_Doom.demo_p;
    GVL_Doom.demo_p := ADR(GVL_Doom.demo_p[1]);
    GVL_Doom.arxPlayeringame[i] := pT10^ <> 0;
END_FOR
IF GVL_Doom.arxPlayeringame[1] THEN
    GVL_Doom.xNetgame := TRUE;
    GVL_Doom.xNetdemo := TRUE;
END_IF
G_InitNew(skill, episode, map);
GVL_Doom.xUsergame := FALSE;
GVL_Doom.xDemoplayback := TRUE;
''', None),
("method", "G_CheckDemoStatus", '''// Called after a death or level completion to allow demos to be cleaned up
// Returns true if a new demo loop action will take place
METHOD G_CheckDemoStatus : BOOL
''', '''IF GVL_Doom.xDemoplayback THEN
    GVL_Doom.xDemoplayback := FALSE;
    GVL_Doom.xNetdemo := FALSE;
    GVL_Doom.xNetgame := FALSE;
    GVL_Doom.deathmatch := 0;
    GVL_Doom.arxPlayeringame[3] := FALSE;
    GVL_Doom.arxPlayeringame[2] := GVL_Doom.arxPlayeringame[3];
    GVL_Doom.arxPlayeringame[1] := GVL_Doom.arxPlayeringame[2];
    GVL_Doom.xRespawnparm := FALSE;
    GVL_Doom.xFastparm := FALSE;
    GVL_Doom.xNomonsters := FALSE;
    GVL_Doom.consoleplayer := 0;
    GVL_Doom.fbTitle.D_AdvanceDemo();
    G_CheckDemoStatus := TRUE;
    RETURN;
END_IF
G_CheckDemoStatus := FALSE;
''', "BOOL"),
("method", "ST_StartPlayer", '''// The player starts in a level: tell the status bar
METHOD ST_StartPlayer
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.statusplayer := GVL_Doom.consoleplayer;
GVL_Doom.stLink.nNetGame := BOOL_TO_DINT(GVL_Doom.xNetgame);
FOR i := 0 TO 8 DO
    GVL_Doom.stLink.arnStartWeapons[i] := BOOL_TO_DINT(GVL_Doom.arPlayers[GVL_Doom.statusplayer].arxWeaponowned[i]);
END_FOR
GVL_Doom.stLink.nStarts := GVL_Doom.stLink.nStarts + 1;
''', None),
("method", "WI_Start", '''// The score of a finished level for the display
METHOD WI_Start
VAR_INPUT
    w : POINTER TO wbstartstruct_t;
END_VAR
''', '''GVL_Doom.stLink.nScoreEpisode := w^.epsd;
IF (GVL_Doom.gamemode <> GVL_DoomC.RETAIL) AND (w^.epsd > 2) THEN
    GVL_Doom.stLink.nScoreEpisode := w^.epsd - 3;
END_IF
GVL_Doom.stLink.nLast := w^.last;
GVL_Doom.stLink.nNext := w^.next;
GVL_Doom.stLink.nSecretLevel := BOOL_TO_DINT(w^.xDidsecret);
GVL_Doom.stLink.nMaxKills := w^.maxkills;
IF w^.maxkills = 0 THEN
    GVL_Doom.stLink.nMaxKills := 1;
END_IF
GVL_Doom.stLink.nMaxItems := w^.maxitems;
IF w^.maxitems = 0 THEN
    GVL_Doom.stLink.nMaxItems := 1;
END_IF
GVL_Doom.stLink.nMaxSecrets := w^.maxsecret;
IF w^.maxsecret = 0 THEN
    GVL_Doom.stLink.nMaxSecrets := 1;
END_IF
GVL_Doom.stLink.nKills := w^.arPlyr[w^.pnum].skills;
GVL_Doom.stLink.nItems := w^.arPlyr[w^.pnum].sitems;
GVL_Doom.stLink.nSecrets := w^.arPlyr[w^.pnum].ssecret;
GVL_Doom.stLink.nTime := w^.arPlyr[w^.pnum].stime / GVL_DoomC.TICRATE;
GVL_Doom.stLink.nPar := w^.partime / GVL_DoomC.TICRATE;
GVL_Doom.stLink.nScores := GVL_Doom.stLink.nScores + 1;
// intermission music
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_DM2INT, TRUE);
ELSE
    GVL_Doom.fbSounds.S_ChangeMusic(GVL_DoomC.MUS_INTER, TRUE);
END_IF
''', None),
("fb", "FB_DoomGameServer", '''// Small web server on one TCP port. Never waits: every call does what is
// possible right now. "/" is the page, "/s" the endless stream of pictures,
// "/w" all sounds of the WAD, "/k" plus 64 hex digits the keys that are held down,
// "/c" plus a digit chooses the music card, "/e0" and "/e1" turn the sound
// effects off and on. Nothing else is accepted.
FUNCTION_BLOCK FB_DoomGameServer
VAR_INPUT
    uiPort : UINT;
END_VAR
VAR_OUTPUT
    xListening : BOOL;
    udiError : UDINT; // runtime error code if the port could not be opened
    nClients : DINT;
END_VAR
VAR
    arClients : ARRAY[0..5] OF ST_DoomPlayer;
    hListen : POINTER TO BYTE;
    hNew : POINTER TO BYTE;
    stAddress : SOCKADDRESS;
    diAddressSize : DINT;
    diOne : DINT := 1;
    udiResult : UDINT;
    arBytes : ARRAY[0..1023] OF BYTE;
    arText : ARRAY[0..16383] OF BYTE; // all fixed answers behind each other
    nText : DINT;
    nPageStart : DINT;
    nPageEnd : DINT;
    nStreamStart : DINT;
    nStreamEnd : DINT;
    nMissingStart : DINT;
    nMissingEnd : DINT;
    nKeysStart : DINT;
    nKeysEnd : DINT;
    tKeys : LTIME; // last time a browser sent keys
    udiSendError : UDINT;
    xTextReady : BOOL;
    xTried : BOOL;
    tNow : LTIME;
    tTried : LTIME;
    i : DINT;
END_VAR
''', '''tNow := LTIME();
IF NOT xTextReady THEN
    BuildText();
    xTextReady := TRUE;
END_IF

IF NOT xListening THEN
    // Try to open the port, again every 2 seconds
    IF (NOT xTried) OR (tNow - tTried > LTIME#2S) THEN
        xTried := TRUE;
        tTried := tNow;
        OpenPort();
    END_IF
    RETURN;
END_IF

// A new browser?
diAddressSize := SIZEOF(stAddress);
udiResult := 1;
hNew := SysSockAccept(hListen, ADR(stAddress), ADR(diAddressSize), ADR(udiResult));
IF udiResult = 0 THEN
    AddClient(hNew);
END_IF

// Browser gone while a key was down? Let go of all keys.
IF tNow - tKeys > LTIME#1S THEN
    FOR i := 0 TO 31 DO
        GVL_DoomGame.arKeys[i] := 0;
    END_FOR
END_IF

nClients := 0;
FOR i := 0 TO 5 DO
    IF arClients[i].xUsed THEN
        IF arClients[i].nState = 0 THEN
            ReadRequest(i);
        END_IF
        IF arClients[i].nState = 1 THEN
            SendText(i);
        END_IF
        IF arClients[i].nState = 2 THEN
            SendPicture(i);
        END_IF
        IF arClients[i].nState = 3 THEN
            SendSounds(i);
        END_IF
        IF arClients[i].xUsed AND (arClients[i].nState > 0) AND (tNow - arClients[i].tLast > LTIME#5S) THEN
            DropClient(i);
        END_IF
        IF arClients[i].xUsed THEN
            nClients := nClients + 1;
        END_IF
    END_IF
END_FOR
''', None),
("method", "OpenPort", '''// ---- open the TCP port
METHOD PRIVATE OpenPort
VAR
    udiCreate : UDINT;
END_VAR
''', '''hListen := SysSockCreate(SOCKET_AF_INET, SOCKET_STREAM, SOCKET_IPPROTO_TCP, ADR(udiCreate));
IF udiCreate <> 0 THEN
    udiError := udiCreate;
    RETURN;
END_IF
diOne := 1;
udiResult := SysSockSetOption(hListen, SOCKET_SOL, SOCKET_SO_REUSEADDR, ADR(diOne), SIZEOF(diOne));
stAddress.sin_family := SOCKET_AF_INET;
stAddress.sin_port := SysSockHtons(uiPort);
stAddress.sin_addr.ulAddr := 0; // every network card
udiResult := SysSockBind(hListen, ADR(stAddress), SIZEOF(stAddress));
IF udiResult = 0 THEN
    udiResult := SysSockListen(hListen, 5);
END_IF
IF udiResult = 0 THEN
    udiResult := SysSockIoctl(hListen, SOCKET_FIONBIO, ADR(diOne));
END_IF
udiError := udiResult;
IF udiResult = 0 THEN
    xListening := TRUE;
ELSE
    SysSockClose(hListen);
END_IF
''', None),
("method", "AddClient", '''// ---- take a free place for a new browser, or the one silent for longest
METHOD PRIVATE AddClient
VAR_INPUT
    hSock : POINTER TO BYTE;
END_VAR
VAR
    j : DINT;
    nBest : DINT;
END_VAR
''', '''diOne := 1;
udiResult := SysSockIoctl(hSock, SOCKET_FIONBIO, ADR(diOne));
IF udiResult <> 0 THEN
    SysSockClose(hSock); // a socket that can wait would stop this task
    RETURN;
END_IF
udiResult := SysSockSetOption(hSock, SOCKET_IPPROTO_TCP, SOCKET_TCP_NODELAY, ADR(diOne), SIZEOF(diOne));
nBest := 0;
FOR j := 0 TO 5 DO
    IF NOT arClients[j].xUsed THEN
        nBest := j;
        EXIT;
    END_IF
    IF arClients[j].tLast < arClients[nBest].tLast THEN
        nBest := j;
    END_IF
END_FOR
IF arClients[nBest].xUsed THEN
    DropClient(nBest);
END_IF
arClients[nBest].hSocket := hSock;
arClients[nBest].nState := 0;
arClients[nBest].nRequest := 0;
arClients[nBest].nEndMarks := 0;
arClients[nBest].tLast := tNow;
arClients[nBest].xUsed := TRUE;
''', None),
("method", "ReadRequest", '''// ---- read until the blank line, then choose the answer
METHOD PRIVATE ReadRequest
VAR_INPUT
    c : DINT;
END_VAR
VAR
    nGot : DINT;
    j : DINT;
END_VAR
''', '''udiResult := 1;
nGot := TO_DINT(SysSockRecv(arClients[c].hSocket, ADR(arBytes), SIZEOF(arBytes), 0, ADR(udiResult)));
IF (udiResult <> 0) OR (nGot <= 0) OR (nGot > 1024) THEN
    RETURN; // nothing yet; a dead connection loses its place to a new one
END_IF
arClients[c].tLast := tNow;
FOR j := 0 TO nGot - 1 DO
    IF arClients[c].nRequest < 80 THEN
        arClients[c].arRequest[arClients[c].nRequest] := arBytes[j];
        arClients[c].nRequest := arClients[c].nRequest + 1;
    END_IF
    IF arBytes[j] = 10 THEN
        arClients[c].nEndMarks := arClients[c].nEndMarks + 1;
    ELSIF arBytes[j] <> 13 THEN
        arClients[c].nEndMarks := 0;
    END_IF
    IF arClients[c].nEndMarks = 2 THEN
        // Request looks like: GET /s HTTP/1.1
        arClients[c].nState := 1;
        arClients[c].nEndMarks := 0;
        arClients[c].nAfter := 1;
        arClients[c].nPos := nMissingStart;
        arClients[c].nEnd := nMissingEnd;
        IF (arClients[c].arRequest[0] = 71) AND (arClients[c].arRequest[4] = 47) THEN
            IF arClients[c].arRequest[5] = 32 THEN
                arClients[c].nPos := nPageStart;
                arClients[c].nEnd := nPageEnd;
            ELSIF (arClients[c].arRequest[5] = 115) AND (arClients[c].arRequest[6] = 32) THEN
                arClients[c].nPos := nStreamStart;
                arClients[c].nEnd := nStreamEnd;
                arClients[c].nAfter := 2;
            ELSIF GVL_Doom.fbSounds.xReady AND (arClients[c].arRequest[5] = 119) AND (arClients[c].arRequest[6] = 32) THEN
                arClients[c].nPos := nStreamStart;
                arClients[c].nEnd := nStreamEnd;
                arClients[c].nAfter := 3;
            ELSIF (arClients[c].arRequest[5] = 107) AND (arClients[c].nRequest > 70) THEN
                ReadKeys(c);
                arClients[c].nPos := nKeysStart;
                arClients[c].nEnd := nKeysEnd;
                arClients[c].nAfter := 0;
            ELSIF (arClients[c].arRequest[5] = 101) AND (arClients[c].arRequest[7] = 32) THEN
                IF (arClients[c].arRequest[6] = 48) OR (arClients[c].arRequest[6] = 49) THEN
                    GVL_DoomGame.xSoundEffects := arClients[c].arRequest[6] = 49;
                    arClients[c].nPos := nKeysStart;
                    arClients[c].nEnd := nKeysEnd;
                    arClients[c].nAfter := 0;
                END_IF
            ELSIF (arClients[c].arRequest[5] = 99) AND (arClients[c].arRequest[7] = 32) THEN
                IF ChooseCard(BYTE_TO_DINT(arClients[c].arRequest[6]) - 48) THEN
                    arClients[c].nPos := nKeysStart;
                    arClients[c].nEnd := nKeysEnd;
                    arClients[c].nAfter := 0;
                END_IF
            END_IF
        END_IF
        arClients[c].nRequest := 0;
        RETURN;
    END_IF
END_FOR
''', None),
("method", "ChooseCard", '''// ---- the music card that was chosen on the page. FALSE = there is no such card, or it has no instruments
METHOD PRIVATE ChooseCard : BOOL
VAR_INPUT
    nCard : DINT;
END_VAR
''', '''ChooseCard := TRUE;
CASE nCard OF
    0:
        GVL_DoomGame.eSoundCard := E_SoundCard.OFF;
    1:
        GVL_DoomGame.eSoundCard := E_SoundCard.OPL2;
    2:
        ChooseCard := GVL_DoomGameMusic.xSoundFont;
        IF GVL_DoomGameMusic.xSoundFont THEN
            GVL_DoomGame.eSoundCard := E_SoundCard.WAVETABLE;
        END_IF
ELSE
    ChooseCard := FALSE;
END_CASE
''', "BOOL"),
("method", "ReadKeys", '''// ---- 64 hex digits behind "/k": the 32 bytes with the held keys
METHOD PRIVATE ReadKeys
VAR_INPUT
    c : DINT;
END_VAR
VAR
    j : DINT;
    nDigit : DINT;
    nValue : DINT;
END_VAR
''', '''FOR j := 0 TO 63 DO
    nDigit := BYTE_TO_DINT(arClients[c].arRequest[6 + j]);
    IF (nDigit >= 48) AND (nDigit <= 57) THEN
        nDigit := nDigit - 48;
    ELSIF (nDigit >= 97) AND (nDigit <= 102) THEN
        nDigit := nDigit - 87;
    ELSE
        RETURN;
    END_IF
    IF (j MOD 2) = 0 THEN
        nValue := nDigit * 16;
    ELSE
        GVL_DoomGame.arKeys[j / 2] := DINT_TO_BYTE(nValue + nDigit);
    END_IF
END_FOR
tKeys := tNow;
''', None),
("method", "SendText", '''// ---- send the page, or the header of the stream
METHOD PRIVATE SendText
VAR_INPUT
    c : DINT;
END_VAR
VAR
    nSent : DINT;
END_VAR
''', '''udiResult := 1;
nSent := TO_DINT(SysSockSend(arClients[c].hSocket, ADR(arText[arClients[c].nPos]), arClients[c].nEnd - arClients[c].nPos, 0, ADR(udiResult)));
IF (udiResult = 0) AND (nSent > 0) THEN
    arClients[c].nPos := arClients[c].nPos + nSent;
    arClients[c].tLast := tNow;
END_IF
IF arClients[c].nPos >= arClients[c].nEnd THEN
    IF arClients[c].nAfter = 1 THEN
        DropClient(c);
    ELSE
        arClients[c].stPacket.stPicture.PictureNo := 0;
        arClients[c].nSound := 0;
        arClients[c].nPos := 0;
        arClients[c].nEnd := 0;
        arClients[c].nState := arClients[c].nAfter;
    END_IF
END_IF
''', None),
("method", "SendPicture", '''// ---- send the newest picture and the music since the one before, once the one before has left completely
METHOD PRIVATE SendPicture
VAR_INPUT
    c : DINT;
END_VAR
VAR
    udiNew : UDINT;
    nSent : DINT;
    pFrom : POINTER TO BYTE;
    udiMade : UDINT;
    nMusic : DINT;
    eCard : E_SoundCard;
    nSides : DINT;
    udiPlace : UDINT;
    j : DINT;
END_VAR
''', '''IF arClients[c].nPos >= arClients[c].nEnd THEN
    udiNew := GVL_DoomGame.udiNewest;
    nMusic := 0;
    IF (udiNew = 0) OR (udiNew = arClients[c].stPacket.stPicture.PictureNo) THEN
        arClients[c].tLast := tNow;
        RETURN;
    END_IF
    // At most 1/6 second of music, what is older is lost
    udiMade := GVL_DoomGameMusic.udiMade;
    IF arClients[c].stPacket.stPicture.PictureNo > 0 THEN
        nMusic := UDINT_TO_DINT(MIN(udiMade - arClients[c].udiMusic, 8192));
    END_IF
    arClients[c].stPacket.stPicture := GVL_DoomGame.arPictures[UDINT_TO_DINT(udiNew MOD 4)];
    IF GVL_DoomGame.udiNewest - udiNew > 2 THEN
        arClients[c].stPacket.stPicture.PictureNo := 0;
        RETURN; // the game came round to this slot while we copied, take the next one
    END_IF
    // The wavetable card is in stereo: left, right, left, right...
    eCard := GVL_DoomGame.eSoundCard;
    nSides := 1;
    IF eCard = E_SoundCard.WAVETABLE THEN
        nSides := 2;
    END_IF
    FOR j := 0 TO nMusic - 1 DO
        udiPlace := (udiMade - DINT_TO_UDINT(nMusic) + DINT_TO_UDINT(j)) MOD 16384;
        arClients[c].stPacket.ariMusic[j * nSides] := GVL_DoomGameMusic.ariMusic[udiPlace];
        IF nSides = 2 THEN
            arClients[c].stPacket.ariMusic[j * 2 + 1] := GVL_DoomGameMusic.ariMusicRight[udiPlace];
        END_IF
    END_FOR
    arClients[c].stPacket.nMusic := nMusic;
    arClients[c].stPacket.nCard := eCard;
    arClients[c].stPacket.nSoundEffects := BOOL_TO_DINT(GVL_DoomGame.xSoundEffects);
    arClients[c].stPacket.nSoundFont := BOOL_TO_DINT(GVL_DoomGameMusic.xSoundFont);
    arClients[c].udiMusic := udiMade;
    arClients[c].nPos := 0;
    arClients[c].nEnd := 64824 + 2 * nSides * nMusic; // the picture is 64808 bytes, the four numbers are 16
END_IF

pFrom := ADR(arClients[c].stPacket);
udiResult := 1;
nSent := TO_DINT(SysSockSend(arClients[c].hSocket, ADR(pFrom[arClients[c].nPos]), arClients[c].nEnd - arClients[c].nPos, 0, ADR(udiResult)));
IF (udiResult = 0) AND (nSent > 0) THEN
    arClients[c].nPos := arClients[c].nPos + nSent;
    arClients[c].tLast := tNow;
ELSIF udiResult <> 0 THEN
    udiSendError := udiResult; // also set when the network is just busy
END_IF
''', None),
("method", "SendSounds", '''// ---- send all sounds behind each other, each one with its number and size in front
METHOD PRIVATE SendSounds
VAR_INPUT
    c : DINT;
END_VAR
VAR
    nLump : DINT;
    pFrom : POINTER TO BYTE;
END_VAR
''', '''WHILE arClients[c].nPos >= arClients[c].nEnd DO
    // The next sound that is in the WAD
    arClients[c].nSound := arClients[c].nSound + 1;
    IF arClients[c].nSound > 108 THEN
        DropClient(c);
        RETURN;
    END_IF
    nLump := GVL_Doom.fbSounds.arnLump[arClients[c].nSound];
    IF nLump >= 0 THEN
        arClients[c].arSoundHead[0] := arClients[c].nSound;
        arClients[c].arSoundHead[1] := GVL_Doom.fbFiles.W_LumpLength(nLump);
        arClients[c].nPos := -8;
        arClients[c].nEnd := arClients[c].arSoundHead[1];
    END_IF
END_WHILE

// First the 8 bytes with number and size, then the sound itself
IF arClients[c].nPos < 0 THEN
    pFrom := ADR(arClients[c].arSoundHead);
    SendPart(c, ADR(pFrom[arClients[c].nPos + 8]), -arClients[c].nPos);
END_IF
IF arClients[c].nPos >= 0 THEN
    pFrom := GVL_Doom.fbFiles.W_LumpData(GVL_Doom.fbSounds.arnLump[arClients[c].nSound]);
    SendPart(c, ADR(pFrom[arClients[c].nPos]), arClients[c].nEnd - arClients[c].nPos);
END_IF
''', None),
("method", "SendPart", '''// ---- as much as the network takes now
METHOD PRIVATE SendPart
VAR_INPUT
    c : DINT;
    pData : POINTER TO BYTE;
    nBytes : DINT;
END_VAR
VAR
    nSent : DINT;
END_VAR
''', '''udiResult := 1;
nSent := TO_DINT(SysSockSend(arClients[c].hSocket, pData, nBytes, 0, ADR(udiResult)));
IF (udiResult = 0) AND (nSent > 0) THEN
    arClients[c].nPos := arClients[c].nPos + nSent;
    arClients[c].tLast := tNow;
END_IF
''', None),
("method", "DropClient", '''// ---- close one connection
METHOD PRIVATE DropClient
VAR_INPUT
    c : DINT;
END_VAR
VAR
    udiClose : UDINT;
END_VAR
''', '''udiClose := SysSockClose(arClients[c].hSocket);
arClients[c].xUsed := FALSE;
''', None),
("method", "BuildText", '''// ---- put the fixed answers in one buffer
METHOD PRIVATE BuildText
VAR
    j : DINT;
END_VAR
''', '''nText := 0;
nPageStart := nText;
AddText('HTTP/1.1 200 OK$R$NContent-Type: text/html; charset=utf-8$R$NCache-Control: no-store$R$NConnection: close$R$N$R$N');
FOR j := 0 TO GVL_DoomGamePage.LAST_LINE DO
    AddText(GVL_DoomGamePage.arsPage[j]);
END_FOR
nPageEnd := nText;
nStreamStart := nText;
AddText('HTTP/1.1 200 OK$R$NContent-Type: application/octet-stream$R$NX-Content-Type-Options: nosniff$R$NCache-Control: no-store$R$NConnection: close$R$N$R$N');
nStreamEnd := nText;
nMissingStart := nText;
AddText('HTTP/1.1 404 Not Found$R$NContent-Length: 0$R$NConnection: close$R$N$R$N');
nMissingEnd := nText;
nKeysStart := nText;
AddText('HTTP/1.1 204 No Content$R$N$R$N');
nKeysEnd := nText;
''', None),
("method", "AddText", '''// ---- add one string to the buffer
METHOD PRIVATE AddText
VAR_INPUT
    sText : STRING(250);
END_VAR
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 249 DO
    IF (sText[j] = 0) OR (nText > 16383) THEN
        EXIT;
    END_IF
    arText[nText] := sText[j];
    nText := nText + 1;
END_FOR
''', None),
("method", "FB_Exit", '''// ---- called by CODESYS before a download or reset: give the port back
METHOD FB_Exit : BOOL
VAR_INPUT
    bInCopyCode : BOOL;
END_VAR
VAR
    j : DINT;
    udiClose : UDINT;
END_VAR
''', '''IF NOT bInCopyCode THEN
    FOR j := 0 TO 5 DO
        IF arClients[j].xUsed THEN
            DropClient(j);
        END_IF
    END_FOR
    IF xListening THEN
        udiClose := SysSockClose(hListen);
        xListening := FALSE;
    END_IF
END_IF
FB_Exit := TRUE;
''', "BOOL"),
("fb", "FB_DoomGeometry", '''// Lines, sides, distances and what is in a block of the map.
// Translated from id Software's p_maputl.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomGeometry
''', '''
''', None),
("method", "P_AproxDistance", '''// Gives an estimation of distance (not exact)
METHOD P_AproxDistance : DINT
VAR_INPUT
    dx : DINT;
    dy : DINT;
END_VAR
''', '''dx := ABS(dx);
dy := ABS(dy);
IF dx < dy THEN
    P_AproxDistance := dx + dy - DoomShr(dx, 1);
    RETURN;
END_IF
P_AproxDistance := dx + dy - DoomShr(dy, 1);
''', "DINT"),
("method", "P_PointOnLineSide", '''// Returns 0 or 1
METHOD P_PointOnLineSide : DINT
VAR_INPUT
    x : DINT;
    y : DINT;
    line : POINTER TO line_t;
END_VAR
VAR
    dx : DINT;
    dy : DINT;
    left1 : DINT;
    right1 : DINT;
END_VAR
''', '''IF line^.dx = 0 THEN
    IF x <= line^.v1^.x THEN
        P_PointOnLineSide := BOOL_TO_DINT(line^.dy > 0);
        RETURN;
    END_IF
    P_PointOnLineSide := BOOL_TO_DINT(line^.dy < 0);
    RETURN;
END_IF
IF line^.dy = 0 THEN
    IF y <= line^.v1^.y THEN
        P_PointOnLineSide := BOOL_TO_DINT(line^.dx < 0);
        RETURN;
    END_IF
    P_PointOnLineSide := BOOL_TO_DINT(line^.dx > 0);
    RETURN;
END_IF
dx := x - line^.v1^.x;
dy := y - line^.v1^.y;
left1 := DoomMul(DoomShr(line^.dy, GVL_DoomC.FRACBITS), dx);
right1 := DoomMul(dy, DoomShr(line^.dx, GVL_DoomC.FRACBITS));
IF right1 < left1 THEN
    // front side
    P_PointOnLineSide := 0;
    RETURN;
END_IF
// back side
P_PointOnLineSide := 1;
''', "DINT"),
("method", "P_BoxOnLineSide", '''// Considers the line to be infinite
// Returns side 0 or 1, -1 if box crosses the line.
METHOD P_BoxOnLineSide : DINT
VAR_INPUT
    tmbox : POINTER TO DINT;
    ld1 : POINTER TO line_t;
END_VAR
VAR
    p1 : DINT;
    p2 : DINT;
END_VAR
''', '''p1 := 0;
p2 := 0;
CASE ld1^.slopetype OF
    0: // ST_HORIZONTAL
        p1 := BOOL_TO_DINT(tmbox[GVL_DoomC.BOXTOP] > ld1^.v1^.y);
        p2 := BOOL_TO_DINT(tmbox[GVL_DoomC.BOXBOTTOM] > ld1^.v1^.y);
        IF ld1^.dx < 0 THEN
            p1 := DWORD_TO_DINT(DINT_TO_DWORD(p1) XOR 1);
            p2 := DWORD_TO_DINT(DINT_TO_DWORD(p2) XOR 1);
        END_IF
    1: // ST_VERTICAL
        p1 := BOOL_TO_DINT(tmbox[GVL_DoomC.BOXRIGHT] < ld1^.v1^.x);
        p2 := BOOL_TO_DINT(tmbox[GVL_DoomC.BOXLEFT] < ld1^.v1^.x);
        IF ld1^.dy < 0 THEN
            p1 := DWORD_TO_DINT(DINT_TO_DWORD(p1) XOR 1);
            p2 := DWORD_TO_DINT(DINT_TO_DWORD(p2) XOR 1);
        END_IF
    2: // ST_POSITIVE
        p1 := P_PointOnLineSide(tmbox[GVL_DoomC.BOXLEFT], tmbox[GVL_DoomC.BOXTOP], ld1);
        p2 := P_PointOnLineSide(tmbox[GVL_DoomC.BOXRIGHT], tmbox[GVL_DoomC.BOXBOTTOM], ld1);
    3: // ST_NEGATIVE
        p1 := P_PointOnLineSide(tmbox[GVL_DoomC.BOXRIGHT], tmbox[GVL_DoomC.BOXTOP], ld1);
        p2 := P_PointOnLineSide(tmbox[GVL_DoomC.BOXLEFT], tmbox[GVL_DoomC.BOXBOTTOM], ld1);
END_CASE
IF p1 = p2 THEN
    P_BoxOnLineSide := p1;
    RETURN;
END_IF
P_BoxOnLineSide := -1;
''', "DINT"),
("method", "R_PointOnSide", '''// Traverse BSP (sub) tree,
// check point against partition plane.
// Returns side 0 (front) or 1 (back).
METHOD R_PointOnSide : DINT
VAR_INPUT
    x : DINT;
    y : DINT;
    node : POINTER TO node_t;
END_VAR
VAR
    dx : DINT;
    dy : DINT;
    left1 : DINT;
    right1 : DINT;
END_VAR
''', '''IF node^.dx = 0 THEN
    IF x <= node^.x THEN
        R_PointOnSide := BOOL_TO_DINT(node^.dy > 0);
        RETURN;
    END_IF
    R_PointOnSide := BOOL_TO_DINT(node^.dy < 0);
    RETURN;
END_IF
IF node^.dy = 0 THEN
    IF y <= node^.y THEN
        R_PointOnSide := BOOL_TO_DINT(node^.dx < 0);
        RETURN;
    END_IF
    R_PointOnSide := BOOL_TO_DINT(node^.dx > 0);
    RETURN;
END_IF
dx := x - node^.x;
dy := y - node^.y;
// Try to quickly decide by looking at sign bits.
IF (DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(node^.dy) XOR DINT_TO_DWORD(node^.dx))) XOR DINT_TO_DWORD(dx))) XOR DINT_TO_DWORD(dy))) AND 16#80000000) <> 0 THEN
    IF (DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(node^.dy) XOR DINT_TO_DWORD(dx))) AND 16#80000000) <> 0 THEN
        // (left is negative)
        R_PointOnSide := 1;
        RETURN;
    END_IF
    R_PointOnSide := 0;
    RETURN;
END_IF
left1 := DoomMul(DoomShr(node^.dy, GVL_DoomC.FRACBITS), dx);
right1 := DoomMul(dy, DoomShr(node^.dx, GVL_DoomC.FRACBITS));
IF right1 < left1 THEN
    // front side
    R_PointOnSide := 0;
    RETURN;
END_IF
// back side
R_PointOnSide := 1;
''', "DINT"),
("method", "P_PointOnDivlineSide", '''// Returns 0 or 1.
METHOD P_PointOnDivlineSide : DINT
VAR_INPUT
    x : DINT;
    y : DINT;
    line : POINTER TO divline_t;
END_VAR
VAR
    dx : DINT;
    dy : DINT;
    left1 : DINT;
    right1 : DINT;
END_VAR
''', '''IF line^.dx = 0 THEN
    IF x <= line^.x THEN
        P_PointOnDivlineSide := BOOL_TO_DINT(line^.dy > 0);
        RETURN;
    END_IF
    P_PointOnDivlineSide := BOOL_TO_DINT(line^.dy < 0);
    RETURN;
END_IF
IF line^.dy = 0 THEN
    IF y <= line^.y THEN
        P_PointOnDivlineSide := BOOL_TO_DINT(line^.dx < 0);
        RETURN;
    END_IF
    P_PointOnDivlineSide := BOOL_TO_DINT(line^.dx > 0);
    RETURN;
END_IF
dx := x - line^.x;
dy := y - line^.y;
// try to quickly decide by looking at sign bits
IF (DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(line^.dy) XOR DINT_TO_DWORD(line^.dx))) XOR DINT_TO_DWORD(dx))) XOR DINT_TO_DWORD(dy))) AND 16#80000000) <> 0 THEN
    IF (DINT_TO_DWORD(DWORD_TO_DINT(DINT_TO_DWORD(line^.dy) XOR DINT_TO_DWORD(dx))) AND 16#80000000) <> 0 THEN
        // (left is negative)
        P_PointOnDivlineSide := 1;
        RETURN;
    END_IF
    P_PointOnDivlineSide := 0;
    RETURN;
END_IF
left1 := DoomMul(DoomShr(line^.dy, 8), DoomShr(dx, 8));
right1 := DoomMul(DoomShr(dy, 8), DoomShr(line^.dx, 8));
IF right1 < left1 THEN
    // front side
    P_PointOnDivlineSide := 0;
    RETURN;
END_IF
// back side
P_PointOnDivlineSide := 1;
''', "DINT"),
("method", "P_MakeDivline", '''METHOD P_MakeDivline
VAR_INPUT
    li : POINTER TO line_t;
    dl : POINTER TO divline_t;
END_VAR
''', '''dl^.x := li^.v1^.x;
dl^.y := li^.v1^.y;
dl^.dx := li^.dx;
dl^.dy := li^.dy;
''', None),
("method", "P_InterceptVector", '''// Returns the fractional intercept point
// along the first divline.
// This is only called by the addthings
// and addlines traversers.
METHOD P_InterceptVector : DINT
VAR_INPUT
    v2 : POINTER TO divline_t;
    v1 : POINTER TO divline_t;
END_VAR
VAR
    frac : DINT;
    num : DINT;
    den : DINT;
END_VAR
''', '''den := DoomMul(DoomShr(v1^.dy, 8), v2^.dx) - DoomMul(DoomShr(v1^.dx, 8), v2^.dy);
IF den = 0 THEN
    P_InterceptVector := 0;
    RETURN;
END_IF
num := DoomMul(DoomShr(v1^.x - v2^.x, 8), v1^.dy) + DoomMul(DoomShr(v2^.y - v1^.y, 8), v1^.dx);
frac := DoomDiv(num, den);
P_InterceptVector := frac;
''', "DINT"),
("method", "P_LineOpening", '''METHOD P_LineOpening
VAR_INPUT
    linedef : POINTER TO line_t;
END_VAR
VAR
    front : POINTER TO sector_t;
    back : POINTER TO sector_t;
END_VAR
''', '''IF INT_TO_DINT(linedef^.arSidenum[1]) = -1 THEN
    // single sided line
    GVL_Doom.openrange := 0;
    RETURN;
END_IF
front := linedef^.frontsector;
back := linedef^.backsector;
IF front^.ceilingheight < back^.ceilingheight THEN
    GVL_Doom.opentop := front^.ceilingheight;
ELSE
    GVL_Doom.opentop := back^.ceilingheight;
END_IF
IF front^.floorheight > back^.floorheight THEN
    GVL_Doom.openbottom := front^.floorheight;
    GVL_Doom.lowfloor := back^.floorheight;
ELSE
    GVL_Doom.openbottom := back^.floorheight;
    GVL_Doom.lowfloor := front^.floorheight;
END_IF
GVL_Doom.openrange := GVL_Doom.opentop - GVL_Doom.openbottom;
''', None),
("method", "P_UnsetThingPosition", '''// THING POSITION SETTING
// Unlinks a thing from block map and sectors.
// On each position change, BLOCKMAP and other
// lookups maintaining lists ot things inside
// these structures need to be updated.
METHOD P_UnsetThingPosition
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    blockx : DINT;
    blocky : DINT;
END_VAR
''', '''IF (thing^.flags AND GVL_DoomC.MF_NOSECTOR) = 0 THEN
    // inert things don't need to be in blockmap?
    // unlink from subsector
    IF thing^.snext <> 0 THEN
        thing^.snext^.sprev := thing^.sprev;
    END_IF
    IF thing^.sprev <> 0 THEN
        thing^.sprev^.snext := thing^.snext;
    ELSE
        thing^.subsector^.sector^.thinglist := thing^.snext;
    END_IF
END_IF
IF (thing^.flags AND GVL_DoomC.MF_NOBLOCKMAP) = 0 THEN
    // inert things don't need to be in blockmap
    // unlink from block map
    IF thing^.bnext <> 0 THEN
        thing^.bnext^.bprev := thing^.bprev;
    END_IF
    IF thing^.bprev <> 0 THEN
        thing^.bprev^.bnext := thing^.bnext;
    ELSE
        blockx := DoomShr(thing^.x - GVL_Doom.bmaporgx, GVL_DoomC.MAPBLOCKSHIFT);
        blocky := DoomShr(thing^.y - GVL_Doom.bmaporgy, GVL_DoomC.MAPBLOCKSHIFT);
        IF blockx >= 0 AND_THEN blockx < GVL_Doom.bmapwidth AND_THEN blocky >= 0 AND_THEN blocky < GVL_Doom.bmapheight THEN
            GVL_Doom.blocklinks[blocky * GVL_Doom.bmapwidth + blockx] := thing^.bnext;
        END_IF
    END_IF
END_IF
''', None),
("method", "P_SetThingPosition", '''// Links a thing into both a block and a subsector
// based on it's x y.
// Sets thing->subsector properly
METHOD P_SetThingPosition
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    ss : POINTER TO subsector_t;
    sec : POINTER TO sector_t;
    blockx : DINT;
    blocky : DINT;
    link : POINTER TO POINTER TO mobj_t;
END_VAR
''', '''// link into subsector
ss := R_PointInSubsector(thing^.x, thing^.y);
thing^.subsector := ss;
IF (thing^.flags AND GVL_DoomC.MF_NOSECTOR) = 0 THEN
    // invisible things don't go into the sector links
    sec := ss^.sector;
    thing^.sprev := 0;
    thing^.snext := sec^.thinglist;
    IF sec^.thinglist <> 0 THEN
        sec^.thinglist^.sprev := thing;
    END_IF
    sec^.thinglist := thing;
END_IF
// link into blockmap
IF (thing^.flags AND GVL_DoomC.MF_NOBLOCKMAP) = 0 THEN
    // inert things don't need to be in blockmap
    blockx := DoomShr(thing^.x - GVL_Doom.bmaporgx, GVL_DoomC.MAPBLOCKSHIFT);
    blocky := DoomShr(thing^.y - GVL_Doom.bmaporgy, GVL_DoomC.MAPBLOCKSHIFT);
    IF blockx >= 0 AND_THEN blockx < GVL_Doom.bmapwidth AND_THEN blocky >= 0 AND_THEN blocky < GVL_Doom.bmapheight THEN
        link := ADR(GVL_Doom.blocklinks[blocky * GVL_Doom.bmapwidth + blockx]);
        thing^.bprev := 0;
        thing^.bnext := link^;
        IF link^ <> 0 THEN
            link^^.bprev := thing;
        END_IF
        link^ := thing;
    ELSE
        // thing is off the map
        thing^.bprev := 0;
        thing^.bnext := thing^.bprev;
    END_IF
END_IF
''', None),
("method", "P_BlockLinesIterator", '''// BLOCK MAP ITERATORS
// For each line/thing in the given mapblock,
// call the passed PIT_* function.
// If the function returns false,
// exit with false without checking anything else.
// The validcount flags are used to avoid checking lines
// that are marked in multiple mapblocks,
// so increment validcount before the first call
// to P_BlockLinesIterator, then make one or more calls
// to it.
METHOD P_BlockLinesIterator : BOOL
VAR_INPUT
    x : DINT;
    y : DINT;
    func : DINT;
END_VAR
VAR
    offset : DINT;
    list : POINTER TO INT;
    ld1 : POINTER TO line_t;
END_VAR
''', '''IF x < 0 OR_ELSE y < 0 OR_ELSE x >= GVL_Doom.bmapwidth OR_ELSE y >= GVL_Doom.bmapheight THEN
    P_BlockLinesIterator := TRUE;
    RETURN;
END_IF
offset := y * GVL_Doom.bmapwidth + x;
offset := INT_TO_DINT(GVL_Doom.blockmap[offset]);
list := ADR(GVL_Doom.blockmaplump[offset]);
WHILE INT_TO_DINT(list^) <> -1 DO
    ld1 := ADR(GVL_Doom.lines[INT_TO_DINT(list^)]);
    IF ld1^.validcount = GVL_Doom.validcount THEN
        // line has already been checked
        list := ADR(list[1]);
        CONTINUE;
    END_IF
    ld1^.validcount := GVL_Doom.validcount;
    IF NOT GVL_Doom.fbActions.CheckLine(func, ld1) THEN
        P_BlockLinesIterator := FALSE;
        RETURN;
    END_IF
    list := ADR(list[1]);
END_WHILE
// everything was checked
P_BlockLinesIterator := TRUE;
''', "BOOL"),
("method", "P_BlockThingsIterator", '''{attribute 'estimated-stack-usage' := '8000'}
METHOD P_BlockThingsIterator : BOOL
VAR_INPUT
    x : DINT;
    y : DINT;
    func : DINT;
END_VAR
VAR
    mobj : POINTER TO mobj_t;
END_VAR
''', '''IF x < 0 OR_ELSE y < 0 OR_ELSE x >= GVL_Doom.bmapwidth OR_ELSE y >= GVL_Doom.bmapheight THEN
    P_BlockThingsIterator := TRUE;
    RETURN;
END_IF
mobj := GVL_Doom.blocklinks[y * GVL_Doom.bmapwidth + x];
WHILE mobj <> 0 DO
    IF NOT GVL_Doom.fbActions.CheckThing(func, mobj) THEN
        P_BlockThingsIterator := FALSE;
        RETURN;
    END_IF
    mobj := mobj^.bnext;
END_WHILE
P_BlockThingsIterator := TRUE;
''', "BOOL"),
("method", "PIT_AddLineIntercepts", '''// PIT_AddLineIntercepts.
// Looks for lines in the given block
// that intercept the given trace
// to add to the intercepts list.
// A line is crossed if its endpoints
// are on opposite sides of the trace.
// Returns true if earlyout and a solid line hit.
METHOD PIT_AddLineIntercepts : BOOL
VAR_INPUT
    ld1 : POINTER TO line_t;
END_VAR
VAR
    s1 : DINT;
    s2 : DINT;
    frac : DINT;
    dl : divline_t;
END_VAR
''', '''// avoid precision problems with two routines
IF GVL_Doom.trace.dx > GVL_DoomC.FRACUNIT * 16 OR_ELSE GVL_Doom.trace.dy > GVL_DoomC.FRACUNIT * 16 OR_ELSE GVL_Doom.trace.dx < -1048576 OR_ELSE GVL_Doom.trace.dy < -1048576 THEN
    s1 := P_PointOnDivlineSide(ld1^.v1^.x, ld1^.v1^.y, ADR(GVL_Doom.trace));
    s2 := P_PointOnDivlineSide(ld1^.v2^.x, ld1^.v2^.y, ADR(GVL_Doom.trace));
ELSE
    s1 := P_PointOnLineSide(GVL_Doom.trace.x, GVL_Doom.trace.y, ld1);
    s2 := P_PointOnLineSide(GVL_Doom.trace.x + GVL_Doom.trace.dx, GVL_Doom.trace.y + GVL_Doom.trace.dy, ld1);
END_IF
IF s1 = s2 THEN
    // line isn't crossed
    PIT_AddLineIntercepts := TRUE;
    RETURN;
END_IF
// hit the line
P_MakeDivline(ld1, ADR(dl));
frac := P_InterceptVector(ADR(GVL_Doom.trace), ADR(dl));
IF frac < 0 THEN
    // behind source
    PIT_AddLineIntercepts := TRUE;
    RETURN;
END_IF
// try to early out the check
IF GVL_Doom.xEarlyout AND_THEN frac < GVL_DoomC.FRACUNIT AND_THEN ld1^.backsector = 0 THEN
    // stop checking
    PIT_AddLineIntercepts := FALSE;
    RETURN;
END_IF
IF GVL_Doom.numintercepts < GVL_DoomC.MAXINTERCEPTS THEN
    GVL_Doom.arIntercepts[GVL_Doom.numintercepts].frac := frac;
    GVL_Doom.arIntercepts[GVL_Doom.numintercepts].xIsaline := TRUE;
    GVL_Doom.arIntercepts[GVL_Doom.numintercepts].line := ld1;
    GVL_Doom.numintercepts := GVL_Doom.numintercepts + 1;
END_IF
// continue
PIT_AddLineIntercepts := TRUE;
''', "BOOL"),
("method", "PIT_AddThingIntercepts", '''METHOD PIT_AddThingIntercepts : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    x1 : DINT;
    y1 : DINT;
    x2 : DINT;
    y2 : DINT;
    s1 : DINT;
    s2 : DINT;
    xTracepositive : BOOL;
    dl : divline_t;
    frac : DINT;
END_VAR
''', '''xTracepositive := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.trace.dx) XOR DINT_TO_DWORD(GVL_Doom.trace.dy)) > 0;
// check a corner to corner crossection for hit
IF xTracepositive THEN
    x1 := thing^.x - thing^.radius;
    y1 := thing^.y + thing^.radius;
    x2 := thing^.x + thing^.radius;
    y2 := thing^.y - thing^.radius;
ELSE
    x1 := thing^.x - thing^.radius;
    y1 := thing^.y - thing^.radius;
    x2 := thing^.x + thing^.radius;
    y2 := thing^.y + thing^.radius;
END_IF
s1 := P_PointOnDivlineSide(x1, y1, ADR(GVL_Doom.trace));
s2 := P_PointOnDivlineSide(x2, y2, ADR(GVL_Doom.trace));
IF s1 = s2 THEN
    // line isn't crossed
    PIT_AddThingIntercepts := TRUE;
    RETURN;
END_IF
dl.x := x1;
dl.y := y1;
dl.dx := x2 - x1;
dl.dy := y2 - y1;
frac := P_InterceptVector(ADR(GVL_Doom.trace), ADR(dl));
IF frac < 0 THEN
    // behind source
    PIT_AddThingIntercepts := TRUE;
    RETURN;
END_IF
IF GVL_Doom.numintercepts < GVL_DoomC.MAXINTERCEPTS THEN
    GVL_Doom.arIntercepts[GVL_Doom.numintercepts].frac := frac;
    GVL_Doom.arIntercepts[GVL_Doom.numintercepts].xIsaline := FALSE;
    GVL_Doom.arIntercepts[GVL_Doom.numintercepts].thing := thing;
    GVL_Doom.numintercepts := GVL_Doom.numintercepts + 1;
END_IF
// keep going
PIT_AddThingIntercepts := TRUE;
''', "BOOL"),
("method", "R_PointInSubsector", '''METHOD R_PointInSubsector : POINTER TO subsector_t
VAR_INPUT
    x : DINT;
    y : DINT;
END_VAR
VAR
    node : POINTER TO node_t;
    side : DINT;
    nodenum : DINT;
END_VAR
''', '''// single subsector is a special case
IF GVL_Doom.numnodes = 0 THEN
    R_PointInSubsector := GVL_Doom.subsectors;
    RETURN;
END_IF
nodenum := GVL_Doom.numnodes - 1;
WHILE DWORD_TO_DINT(DINT_TO_DWORD(nodenum) AND 16#8000) = 0 DO
    node := ADR(GVL_Doom.nodes[nodenum]);
    side := R_PointOnSide(x, y, node);
    nodenum := WORD_TO_DINT(node^.arChildren[side]);
END_WHILE
R_PointInSubsector := ADR(GVL_Doom.subsectors[DWORD_TO_DINT(DINT_TO_DWORD(nodenum) AND NOT 16#8000)]);
''', "POINTER"),
("method", "P_PathTraverse", '''// Traces a line from x1,y1 to x2,y2,
// calling the traverser function for each.
// Returns true if the traverser function returns true
// for all lines.
METHOD P_PathTraverse : BOOL
VAR_INPUT
    x1 : DINT;
    y1 : DINT;
    x2 : DINT;
    y2 : DINT;
    flags : DINT;
    trav : DINT;
END_VAR
VAR
    xt1 : DINT;
    yt1 : DINT;
    xt2 : DINT;
    yt2 : DINT;
    xstep : DINT;
    ystep : DINT;
    partial : DINT;
    xintercept : DINT;
    yintercept : DINT;
    mapx : DINT;
    mapy : DINT;
    mapxstep : DINT;
    mapystep : DINT;
    count : DINT;
END_VAR
''', '''GVL_Doom.xEarlyout := DWORD_TO_DINT(DINT_TO_DWORD(flags) AND 4) <> 0;
GVL_Doom.validcount := GVL_Doom.validcount + 1;
GVL_Doom.numintercepts := 0;
IF DWORD_TO_DINT(DINT_TO_DWORD(x1 - GVL_Doom.bmaporgx) AND 16#7FFFFF) = 0 THEN
    // don't side exactly on a line
    x1 := x1 + GVL_DoomC.FRACUNIT;
END_IF
IF DWORD_TO_DINT(DINT_TO_DWORD(y1 - GVL_Doom.bmaporgy) AND 16#7FFFFF) = 0 THEN
    // don't side exactly on a line
    y1 := y1 + GVL_DoomC.FRACUNIT;
END_IF
GVL_Doom.trace.x := x1;
GVL_Doom.trace.y := y1;
GVL_Doom.trace.dx := x2 - x1;
GVL_Doom.trace.dy := y2 - y1;
x1 := x1 - GVL_Doom.bmaporgx;
y1 := y1 - GVL_Doom.bmaporgy;
xt1 := DoomShr(x1, GVL_DoomC.MAPBLOCKSHIFT);
yt1 := DoomShr(y1, GVL_DoomC.MAPBLOCKSHIFT);
x2 := x2 - GVL_Doom.bmaporgx;
y2 := y2 - GVL_Doom.bmaporgy;
xt2 := DoomShr(x2, GVL_DoomC.MAPBLOCKSHIFT);
yt2 := DoomShr(y2, GVL_DoomC.MAPBLOCKSHIFT);
IF xt2 > xt1 THEN
    mapxstep := 1;
    partial := GVL_DoomC.FRACUNIT - DWORD_TO_DINT(DINT_TO_DWORD(DoomShr(x1, GVL_DoomC.MAPBTOFRAC)) AND 16#FFFF);
    ystep := DoomDiv(y2 - y1, ABS(x2 - x1));
ELSIF xt2 < xt1 THEN
    mapxstep := -1;
    partial := DWORD_TO_DINT(DINT_TO_DWORD(DoomShr(x1, GVL_DoomC.MAPBTOFRAC)) AND 16#FFFF);
    ystep := DoomDiv(y2 - y1, ABS(x2 - x1));
ELSE
    mapxstep := 0;
    partial := GVL_DoomC.FRACUNIT;
    ystep := 256 * GVL_DoomC.FRACUNIT;
END_IF
yintercept := DoomShr(y1, GVL_DoomC.MAPBTOFRAC) + DoomMul(partial, ystep);
IF yt2 > yt1 THEN
    mapystep := 1;
    partial := GVL_DoomC.FRACUNIT - DWORD_TO_DINT(DINT_TO_DWORD(DoomShr(y1, GVL_DoomC.MAPBTOFRAC)) AND 16#FFFF);
    xstep := DoomDiv(x2 - x1, ABS(y2 - y1));
ELSIF yt2 < yt1 THEN
    mapystep := -1;
    partial := DWORD_TO_DINT(DINT_TO_DWORD(DoomShr(y1, GVL_DoomC.MAPBTOFRAC)) AND 16#FFFF);
    xstep := DoomDiv(x2 - x1, ABS(y2 - y1));
ELSE
    mapystep := 0;
    partial := GVL_DoomC.FRACUNIT;
    xstep := 256 * GVL_DoomC.FRACUNIT;
END_IF
xintercept := DoomShr(x1, GVL_DoomC.MAPBTOFRAC) + DoomMul(partial, xstep);
// Step through map blocks.
// Count is present to prevent a round off error
// from skipping the break.
mapx := xt1;
mapy := yt1;
FOR count := 0 TO 63 DO
    IF DWORD_TO_DINT(DINT_TO_DWORD(flags) AND 1) <> 0 THEN
        IF NOT P_BlockLinesIterator(mapx, mapy, GVL_DoomC.F_PIT_ADD_LINE_INTERCEPTS) THEN
            // early out
            P_PathTraverse := FALSE;
            RETURN;
        END_IF
    END_IF
    IF DWORD_TO_DINT(DINT_TO_DWORD(flags) AND 2) <> 0 THEN
        IF NOT P_BlockThingsIterator(mapx, mapy, GVL_DoomC.F_PIT_ADD_THING_INTERCEPTS) THEN
            // early out
            P_PathTraverse := FALSE;
            RETURN;
        END_IF
    END_IF
    IF mapx = xt2 AND_THEN mapy = yt2 THEN
        EXIT;
    END_IF
    IF DoomShr(yintercept, GVL_DoomC.FRACBITS) = mapy THEN
        yintercept := yintercept + ystep;
        mapx := mapx + mapxstep;
    ELSIF DoomShr(xintercept, GVL_DoomC.FRACBITS) = mapx THEN
        xintercept := xintercept + xstep;
        mapy := mapy + mapystep;
    END_IF
END_FOR
// go through the sorted list
P_PathTraverse := P_TraverseIntercepts(trav, GVL_DoomC.FRACUNIT);
''', "BOOL"),
("method", "P_TraverseIntercepts", '''// Returns true if the traverser function returns true
// for all lines.
METHOD P_TraverseIntercepts : BOOL
VAR_INPUT
    func : DINT;
    maxfrac : DINT;
END_VAR
VAR
    count : DINT;
    i : DINT;
    dist : DINT;
    in : POINTER TO intercept_t;
END_VAR
''', '''in := 0;
FOR count := 0 TO GVL_Doom.numintercepts - 1 DO
    dist := 2147483647;
    FOR i := 0 TO GVL_Doom.numintercepts - 1 DO
        IF GVL_Doom.arIntercepts[i].frac < dist THEN
            dist := GVL_Doom.arIntercepts[i].frac;
            in := ADR(GVL_Doom.arIntercepts[i]);
        END_IF
    END_FOR
    IF dist > maxfrac THEN
        // checked everything in range
        P_TraverseIntercepts := TRUE;
        RETURN;
    END_IF
    IF NOT GVL_Doom.fbActions.Traverse(func, in) THEN
        // don't bother going farther
        P_TraverseIntercepts := FALSE;
        RETURN;
    END_IF
    in^.frac := 2147483647;
END_FOR
// everything was traversed
P_TraverseIntercepts := TRUE;
''', "BOOL"),
("method", "R_PointToAngle2", '''// R_PointToAngle2
// The direction from the first point to the second
METHOD R_PointToAngle2 : DWORD
VAR_INPUT
    x1 : DINT;
    y1 : DINT;
    x2 : DINT;
    y2 : DINT;
END_VAR
''', '''R_PointToAngle2 := DoomAngle(ADR(GVL_DoomTables.arTantoangle), x2 - x1, y2 - y1);
''', "DWORD"),
("method", "M_ClearBox", '''// An empty box: top, bottom, left, right
METHOD M_ClearBox
VAR_INPUT
    box : POINTER TO DINT;
END_VAR
''', '''box[0] := -2147483647 - 1;
box[1] := 2147483647;
box[2] := 2147483647;
box[3] := -2147483647 - 1;
''', None),
("method", "M_AddToBox", '''// Makes the box big enough for this point
METHOD M_AddToBox
VAR_INPUT
    box : POINTER TO DINT;
    x : DINT;
    y : DINT;
END_VAR
''', '''IF x < box[2] THEN
    box[2] := x;
ELSIF x > box[3] THEN
    box[3] := x;
END_IF
IF y < box[1] THEN
    box[1] := y;
ELSIF y > box[0] THEN
    box[0] := y;
END_IF
''', None),
("fb", "FB_DoomHud", '''// The messages at the top of the screen, and the name of the level on the map.
// Translated from id Software's hu_stuff.c (GPL version 2).
FUNCTION_BLOCK FB_DoomHud
VAR
    pLink : POINTER TO ST_DoomLink;
    pDraw : POINTER TO FB_DoomDraw;
    nStarts : DINT;
    arText : ARRAY[0..87] OF BYTE;
    xShown : BOOL;
    nTime : DINT; // game steps until it goes away
    xForce : BOOL; // "Messages OFF" must be shown too
    xKeep : BOOL; // no other message may replace it
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
    pDrawer : POINTER TO FB_DoomDraw;
END_VAR
''', '''pLink := pShared;
pDraw := pDrawer;
''', None),
("method", "Force", '''// ---- the next message is about the messages themselves
METHOD Force
''', '''xForce := TRUE;
''', None),
("method", "Key", '''// ---- Enter shows the last message again
METHOD Key : BOOL
VAR_INPUT
    nKey : DINT;
END_VAR
''', '''Key := nKey = 13;
IF Key THEN
    xShown := TRUE;
    nTime := 140;
END_IF
''', "BOOL"),
("method", "Tick", '''// ---- after every step of the game
METHOD Tick
VAR
    i : DINT;
END_VAR
''', '''IF nStarts <> pLink^.nStarts THEN
    nStarts := pLink^.nStarts;
    xShown := FALSE;
    xForce := FALSE;
    xKeep := FALSE;
    arText[0] := 0;
END_IF
IF nTime > 0 THEN
    nTime := nTime - 1;
    IF nTime = 0 THEN
        xShown := FALSE;
        xKeep := FALSE;
    END_IF
END_IF
IF ((pLink^.nMessages <> 0) AND NOT xKeep) OR xForce THEN
    IF pLink^.nMessage <> 0 THEN
        FOR i := 0 TO 80 DO
            arText[i] := pLink^.arText[i];
        END_FOR
        pLink^.nMessage := 0;
        xShown := TRUE;
        nTime := 140;
        xKeep := xForce;
        xForce := FALSE;
    END_IF
END_IF
''', None),
("method", "Draw", '''// ---- draw
METHOD Draw
''', '''IF xShown THEN
    pDraw^.Text(ADR(arText), 0, 0, 0, 80);
END_IF
IF pLink^.nMapActive <> 0 THEN
    pDraw^.Text(ADR(pLink^.arTitle), 0, 167 - pDraw^.LineHeight(), 0, 80);
END_IF
''', None),
("fb", "FB_DoomLevel", '''// Starts a level: reads it from the WAD.
// Translated from id Software's p_setup.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomLevel
''', '''
''', None),
("method", "P_LoadVertexes", '''METHOD P_LoadVertexes
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    ml : POINTER TO mapvertex_t;
    li : POINTER TO vertex_t;
END_VAR
''', '''// Determine number of lumps:
// total lump length / vertex record length.
GVL_Doom.numvertexes := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapvertex_t));
// Allocate zone memory for buffer.
GVL_Doom.fbMemory.Take(GVL_Doom.numvertexes * TO_DINT(SIZEOF(vertex_t)));
GVL_Doom.vertexes := ADR(GVL_Doom.pTaken^);
// Load data into cache.
data := GVL_Doom.fbFiles.W_LumpData(lump);
ml := ADR(data^);
li := GVL_Doom.vertexes;
// Copy and convert vertex coordinates,
// internal representation as fixed.
i := 0;
WHILE i < GVL_Doom.numvertexes DO
    li^.x := INT_TO_DINT(ml^.x) * GVL_DoomC.FRACUNIT;
    li^.y := INT_TO_DINT(ml^.y) * GVL_DoomC.FRACUNIT;
    i := i + 1;
    li := ADR(li[1]);
    ml := ADR(ml[1]);
END_WHILE
''', None),
("method", "P_LoadSegs", '''METHOD P_LoadSegs
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    ml : POINTER TO mapseg_t;
    li : POINTER TO seg_t;
    ldef : POINTER TO line_t;
    linedef : DINT;
    side : DINT;
    sidenum : DINT;
END_VAR
''', '''GVL_Doom.numsegs := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapseg_t));
GVL_Doom.fbMemory.Take(GVL_Doom.numsegs * TO_DINT(SIZEOF(seg_t)));
GVL_Doom.segs := ADR(GVL_Doom.pTaken^);
data := GVL_Doom.fbFiles.W_LumpData(lump);
ml := ADR(data^);
li := GVL_Doom.segs;
i := 0;
WHILE i < GVL_Doom.numsegs DO
    li^.v1 := ADR(GVL_Doom.vertexes[INT_TO_DINT(ml^.v1)]);
    li^.v2 := ADR(GVL_Doom.vertexes[INT_TO_DINT(ml^.v2)]);
    li^.angle := DINT_TO_DWORD(INT_TO_DINT(ml^.angle) * GVL_DoomC.FRACUNIT);
    li^.offset := INT_TO_DINT(ml^.offset) * GVL_DoomC.FRACUNIT;
    linedef := INT_TO_DINT(ml^.linedef);
    ldef := ADR(GVL_Doom.lines[linedef]);
    li^.linedef := ldef;
    side := INT_TO_DINT(ml^.side);
    li^.sidedef := ADR(GVL_Doom.sides[INT_TO_DINT(ldef^.arSidenum[side])]);
    li^.frontsector := GVL_Doom.sides[INT_TO_DINT(ldef^.arSidenum[side])].sector;
    IF (ldef^.flags AND GVL_DoomC.ML_TWOSIDED) <> 0 THEN
        sidenum := INT_TO_DINT(ldef^.arSidenum[DWORD_TO_DINT(DINT_TO_DWORD(side) XOR 1)]);
        // impassible window.  Point at side #0 (this may not be
        // the correct Vanilla behavior; however, it seems to work for
        // OTTAWAU.WAD, which is the one place I've seen this trick
        // used).
        IF sidenum < 0 OR_ELSE sidenum >= GVL_Doom.numsides THEN
            li^.backsector := 0;
        ELSE
            li^.backsector := GVL_Doom.sides[sidenum].sector;
        END_IF
    ELSE
        li^.backsector := 0;
    END_IF
    i := i + 1;
    li := ADR(li[1]);
    ml := ADR(ml[1]);
END_WHILE
''', None),
("method", "P_LoadSubsectors", '''METHOD P_LoadSubsectors
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    ms : POINTER TO mapsubsector_t;
    ss : POINTER TO subsector_t;
END_VAR
''', '''GVL_Doom.numsubsectors := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapsubsector_t));
GVL_Doom.fbMemory.Take(GVL_Doom.numsubsectors * TO_DINT(SIZEOF(subsector_t)));
GVL_Doom.subsectors := ADR(GVL_Doom.pTaken^);
data := GVL_Doom.fbFiles.W_LumpData(lump);
ms := ADR(data^);
ss := GVL_Doom.subsectors;
i := 0;
WHILE i < GVL_Doom.numsubsectors DO
    ss^.numlines := ms^.numsegs;
    ss^.firstline := ms^.firstseg;
    i := i + 1;
    ss := ADR(ss[1]);
    ms := ADR(ms[1]);
END_WHILE
''', None),
("method", "P_LoadSectors", '''METHOD P_LoadSectors
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    ms : POINTER TO mapsector_t;
    ss : POINTER TO sector_t;
END_VAR
''', '''GVL_Doom.numsectors := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapsector_t));
GVL_Doom.fbMemory.Take(GVL_Doom.numsectors * TO_DINT(SIZEOF(sector_t)));
GVL_Doom.sectors := ADR(GVL_Doom.pTaken^);
data := GVL_Doom.fbFiles.W_LumpData(lump);
ms := ADR(data^);
ss := GVL_Doom.sectors;
i := 0;
WHILE i < GVL_Doom.numsectors DO
    ss^.floorheight := INT_TO_DINT(ms^.floorheight) * GVL_DoomC.FRACUNIT;
    ss^.ceilingheight := INT_TO_DINT(ms^.ceilingheight) * GVL_DoomC.FRACUNIT;
    ss^.floorpic := DINT_TO_INT(GVL_Doom.fbFiles.R_FlatNumAt(ADR(ms^.arFloorpic[0])));
    ss^.ceilingpic := DINT_TO_INT(GVL_Doom.fbFiles.R_FlatNumAt(ADR(ms^.arCeilingpic[0])));
    ss^.lightlevel := ms^.lightlevel;
    ss^.special := ms^.special;
    ss^.tag := ms^.tag;
    ss^.thinglist := 0;
    i := i + 1;
    ss := ADR(ss[1]);
    ms := ADR(ms[1]);
END_WHILE
''', None),
("method", "P_LoadNodes", '''METHOD P_LoadNodes
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    j : DINT;
    k : DINT;
    mn : POINTER TO mapnode_t;
    no : POINTER TO node_t;
END_VAR
''', '''GVL_Doom.numnodes := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapnode_t));
GVL_Doom.fbMemory.Take(GVL_Doom.numnodes * TO_DINT(SIZEOF(node_t)));
GVL_Doom.nodes := ADR(GVL_Doom.pTaken^);
data := GVL_Doom.fbFiles.W_LumpData(lump);
mn := ADR(data^);
no := GVL_Doom.nodes;
i := 0;
WHILE i < GVL_Doom.numnodes DO
    no^.x := INT_TO_DINT(mn^.x) * GVL_DoomC.FRACUNIT;
    no^.y := INT_TO_DINT(mn^.y) * GVL_DoomC.FRACUNIT;
    no^.dx := INT_TO_DINT(mn^.dx) * GVL_DoomC.FRACUNIT;
    no^.dy := INT_TO_DINT(mn^.dy) * GVL_DoomC.FRACUNIT;
    FOR j := 0 TO 1 DO
        no^.arChildren[j] := mn^.arChildren[j];
        FOR k := 0 TO 3 DO
            no^.arBbox[j][k] := INT_TO_DINT(mn^.arBbox[j][k]) * GVL_DoomC.FRACUNIT;
        END_FOR
    END_FOR
    i := i + 1;
    no := ADR(no[1]);
    mn := ADR(mn[1]);
END_WHILE
''', None),
("method", "P_LoadThings", '''METHOD P_LoadThings
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    mt : POINTER TO mapthing_t;
    spawnthing : mapthing_t;
    numthings : DINT;
    xSpawn : BOOL;
END_VAR
''', '''data := GVL_Doom.fbFiles.W_LumpData(lump);
numthings := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapthing_t));
mt := ADR(data^);
i := 0;
WHILE i < numthings DO
    xSpawn := TRUE;
    // Do not spawn cool, new monsters if !commercial
    IF GVL_Doom.gamemode <> GVL_DoomC.COMMERCIAL THEN
        CASE INT_TO_DINT(mt^.kind) OF
            68, 64, 88, 89, 69, 67, 71, 65, 66, 84:
                // Arachnotron
                // Archvile
                // Boss Brain
                // Boss Shooter
                // Hell Knight
                // Mancubus
                // Pain Elemental
                // Former Human Commando
                // Revenant
                // Wolf SS
                xSpawn := FALSE;
        END_CASE
    END_IF
    IF NOT xSpawn THEN
        EXIT;
    END_IF
    // Do spawn all other stuff.
    spawnthing.x := mt^.x;
    spawnthing.y := mt^.y;
    spawnthing.angle := mt^.angle;
    spawnthing.kind := mt^.kind;
    spawnthing.options := mt^.options;
    GVL_Doom.fbThings.P_SpawnMapThing(ADR(spawnthing));
    i := i + 1;
    mt := ADR(mt[1]);
END_WHILE
''', None),
("method", "P_LoadLineDefs", '''// Also counts secret lines for intermissions.
METHOD P_LoadLineDefs
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    mld : POINTER TO maplinedef_t;
    ld1 : POINTER TO line_t;
    v1 : POINTER TO vertex_t;
    v2 : POINTER TO vertex_t;
END_VAR
''', '''GVL_Doom.numlines := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(maplinedef_t));
GVL_Doom.fbMemory.Take(GVL_Doom.numlines * TO_DINT(SIZEOF(line_t)));
GVL_Doom.lines := ADR(GVL_Doom.pTaken^);
data := GVL_Doom.fbFiles.W_LumpData(lump);
mld := ADR(data^);
ld1 := GVL_Doom.lines;
i := 0;
WHILE i < GVL_Doom.numlines DO
    ld1^.flags := DINT_TO_DWORD(INT_TO_DINT(mld^.flags));
    ld1^.special := mld^.special;
    ld1^.tag := mld^.tag;
    v1 := ADR(GVL_Doom.vertexes[INT_TO_DINT(mld^.v1)]);
    ld1^.v1 := v1;
    v2 := ADR(GVL_Doom.vertexes[INT_TO_DINT(mld^.v2)]);
    ld1^.v2 := v2;
    ld1^.dx := v2^.x - v1^.x;
    ld1^.dy := v2^.y - v1^.y;
    IF ld1^.dx = 0 THEN
        ld1^.slopetype := GVL_DoomC.ST_VERTICAL;
    ELSIF ld1^.dy = 0 THEN
        ld1^.slopetype := GVL_DoomC.ST_HORIZONTAL;
    ELSE
        IF DoomDiv(ld1^.dy, ld1^.dx) > 0 THEN
            ld1^.slopetype := GVL_DoomC.ST_POSITIVE;
        ELSE
            ld1^.slopetype := GVL_DoomC.ST_NEGATIVE;
        END_IF
    END_IF
    IF v1^.x < v2^.x THEN
        ld1^.arBbox[GVL_DoomC.BOXLEFT] := v1^.x;
        ld1^.arBbox[GVL_DoomC.BOXRIGHT] := v2^.x;
    ELSE
        ld1^.arBbox[GVL_DoomC.BOXLEFT] := v2^.x;
        ld1^.arBbox[GVL_DoomC.BOXRIGHT] := v1^.x;
    END_IF
    IF v1^.y < v2^.y THEN
        ld1^.arBbox[GVL_DoomC.BOXBOTTOM] := v1^.y;
        ld1^.arBbox[GVL_DoomC.BOXTOP] := v2^.y;
    ELSE
        ld1^.arBbox[GVL_DoomC.BOXBOTTOM] := v2^.y;
        ld1^.arBbox[GVL_DoomC.BOXTOP] := v1^.y;
    END_IF
    ld1^.arSidenum[0] := mld^.arSidenum[0];
    ld1^.arSidenum[1] := mld^.arSidenum[1];
    IF INT_TO_DINT(ld1^.arSidenum[0]) <> -1 THEN
        ld1^.frontsector := GVL_Doom.sides[INT_TO_DINT(ld1^.arSidenum[0])].sector;
    ELSE
        ld1^.frontsector := 0;
    END_IF
    IF INT_TO_DINT(ld1^.arSidenum[1]) <> -1 THEN
        ld1^.backsector := GVL_Doom.sides[INT_TO_DINT(ld1^.arSidenum[1])].sector;
    ELSE
        ld1^.backsector := 0;
    END_IF
    i := i + 1;
    mld := ADR(mld[1]);
    ld1 := ADR(ld1[1]);
END_WHILE
''', None),
("method", "P_LoadSideDefs", '''METHOD P_LoadSideDefs
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    data : POINTER TO BYTE;
    i : DINT;
    msd : POINTER TO mapsidedef_t;
    sd : POINTER TO side_t;
END_VAR
''', '''GVL_Doom.numsides := GVL_Doom.fbFiles.W_LumpLength(lump) / TO_DINT(SIZEOF(mapsidedef_t));
GVL_Doom.fbMemory.Take(GVL_Doom.numsides * TO_DINT(SIZEOF(side_t)));
GVL_Doom.sides := ADR(GVL_Doom.pTaken^);
data := GVL_Doom.fbFiles.W_LumpData(lump);
msd := ADR(data^);
sd := GVL_Doom.sides;
i := 0;
WHILE i < GVL_Doom.numsides DO
    sd^.textureoffset := INT_TO_DINT(msd^.textureoffset) * GVL_DoomC.FRACUNIT;
    sd^.rowoffset := INT_TO_DINT(msd^.rowoffset) * GVL_DoomC.FRACUNIT;
    sd^.toptexture := DINT_TO_INT(GVL_Doom.fbFiles.R_TextureNumAt(ADR(msd^.arToptexture[0])));
    sd^.bottomtexture := DINT_TO_INT(GVL_Doom.fbFiles.R_TextureNumAt(ADR(msd^.arBottomtexture[0])));
    sd^.midtexture := DINT_TO_INT(GVL_Doom.fbFiles.R_TextureNumAt(ADR(msd^.arMidtexture[0])));
    sd^.sector := ADR(GVL_Doom.sectors[INT_TO_DINT(msd^.sector)]);
    i := i + 1;
    msd := ADR(msd[1]);
    sd := ADR(sd[1]);
END_WHILE
''', None),
("method", "P_GroupLines", '''// Builds sector line lists and subsector sector numbers.
// Finds block bounding boxes for sectors.
METHOD P_GroupLines
VAR
    linebuffer : POINTER TO POINTER TO line_t;
    i : DINT;
    j : DINT;
    li : POINTER TO line_t;
    sector : POINTER TO sector_t;
    ss : POINTER TO subsector_t;
    seg : POINTER TO seg_t;
    arBbox : ARRAY[0..3] OF DINT;
    block : DINT;
    nT1 : DINT;
    nT2 : DINT;
    nT3 : DINT;
    nT4 : DINT;
END_VAR
''', '''// look up sector number for each subsector
ss := GVL_Doom.subsectors;
i := 0;
WHILE i < GVL_Doom.numsubsectors DO
    seg := ADR(GVL_Doom.segs[INT_TO_DINT(ss^.firstline)]);
    ss^.sector := seg^.sidedef^.sector;
    i := i + 1;
    ss := ADR(ss[1]);
END_WHILE
// count number of lines in each sector
li := GVL_Doom.lines;
GVL_Doom.totallines := 0;
i := 0;
WHILE i < GVL_Doom.numlines DO
    GVL_Doom.totallines := GVL_Doom.totallines + 1;
    li^.frontsector^.linecount := li^.frontsector^.linecount + 1;
    IF li^.backsector <> 0 AND_THEN li^.backsector <> li^.frontsector THEN
        li^.backsector^.linecount := li^.backsector^.linecount + 1;
        GVL_Doom.totallines := GVL_Doom.totallines + 1;
    END_IF
    i := i + 1;
    li := ADR(li[1]);
END_WHILE
// build line tables for each sector
GVL_Doom.fbMemory.Take(GVL_Doom.totallines * 8);
linebuffer := ADR(GVL_Doom.pTaken^);
FOR i := 0 TO GVL_Doom.numsectors - 1 DO
    // Assign the line buffer for this sector
    GVL_Doom.sectors[i].lines := linebuffer;
    linebuffer := ADR(linebuffer[GVL_Doom.sectors[i].linecount]);
    // Reset linecount to zero so in the next stage we can count
    // lines into the list.
    GVL_Doom.sectors[i].linecount := 0;
END_FOR
// Assign lines to sectors
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    li := ADR(GVL_Doom.lines[i]);
    IF li^.frontsector <> 0 THEN
        sector := li^.frontsector;
        sector^.lines[sector^.linecount] := li;
        sector^.linecount := sector^.linecount + 1;
    END_IF
    IF li^.backsector <> 0 AND_THEN li^.frontsector <> li^.backsector THEN
        sector := li^.backsector;
        sector^.lines[sector^.linecount] := li;
        sector^.linecount := sector^.linecount + 1;
    END_IF
END_FOR
// Generate bounding boxes for sectors
sector := GVL_Doom.sectors;
i := 0;
WHILE i < GVL_Doom.numsectors DO
    GVL_Doom.fbGeometry.M_ClearBox(ADR(arBbox[0]));
    j := 0;
    WHILE j < sector^.linecount DO
        li := sector^.lines[j];
        GVL_Doom.fbGeometry.M_AddToBox(ADR(arBbox[0]), li^.v1^.x, li^.v1^.y);
        GVL_Doom.fbGeometry.M_AddToBox(ADR(arBbox[0]), li^.v2^.x, li^.v2^.y);
        j := j + 1;
    END_WHILE
    // set the degenmobj_t to the middle of the bounding box
    sector^.soundorg.x := (arBbox[GVL_DoomC.BOXRIGHT] + arBbox[GVL_DoomC.BOXLEFT]) / 2;
    sector^.soundorg.y := (arBbox[GVL_DoomC.BOXTOP] + arBbox[GVL_DoomC.BOXBOTTOM]) / 2;
    // adjust bounding box to map blocks
    block := DoomShr(arBbox[GVL_DoomC.BOXTOP] - GVL_Doom.bmaporgy + GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
    IF block >= GVL_Doom.bmapheight THEN
        nT1 := GVL_Doom.bmapheight - 1;
    ELSE
        nT1 := block;
    END_IF
    block := nT1;
    sector^.arBlockbox[GVL_DoomC.BOXTOP] := block;
    block := DoomShr(arBbox[GVL_DoomC.BOXBOTTOM] - GVL_Doom.bmaporgy - GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
    IF block < 0 THEN
        nT2 := 0;
    ELSE
        nT2 := block;
    END_IF
    block := nT2;
    sector^.arBlockbox[GVL_DoomC.BOXBOTTOM] := block;
    block := DoomShr(arBbox[GVL_DoomC.BOXRIGHT] - GVL_Doom.bmaporgx + GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
    IF block >= GVL_Doom.bmapwidth THEN
        nT3 := GVL_Doom.bmapwidth - 1;
    ELSE
        nT3 := block;
    END_IF
    block := nT3;
    sector^.arBlockbox[GVL_DoomC.BOXRIGHT] := block;
    block := DoomShr(arBbox[GVL_DoomC.BOXLEFT] - GVL_Doom.bmaporgx - GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
    IF block < 0 THEN
        nT4 := 0;
    ELSE
        nT4 := block;
    END_IF
    block := nT4;
    sector^.arBlockbox[GVL_DoomC.BOXLEFT] := block;
    i := i + 1;
    sector := ADR(sector[1]);
END_WHILE
''', None),
("method", "P_SetupLevel", '''METHOD P_SetupLevel
VAR_INPUT
    episode : DINT;
    map : DINT;
    playermask : DINT;
    skill : DINT;
END_VAR
VAR
    i : DINT;
    lumpnum : DINT;
END_VAR
''', '''GVL_Doom.totalsecret := 0;
GVL_Doom.totalitems := GVL_Doom.totalsecret;
GVL_Doom.totalkills := GVL_Doom.totalitems;
GVL_Doom.wminfo.partime := 180;
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    GVL_Doom.arPlayers[i].killcount := 0;
    GVL_Doom.arPlayers[i].secretcount := 0;
    GVL_Doom.arPlayers[i].itemcount := 0;
    GVL_Doom.arPlayers[i].attacker := 0;
END_FOR
// Initial height of PointOfView
// will be set by player think.
GVL_Doom.arPlayers[GVL_Doom.consoleplayer].viewz := 1;
// Make sure all sounds are stopped before the things of the old level are gone
GVL_Doom.fbSounds.S_Start();
GVL_Doom.fbMemory.Z_Clear();
// UNUSED W_Profile ();
GVL_Doom.fbThinkers.P_InitThinkers();
// find map name
lumpnum := GVL_Doom.fbFiles.W_MapLump(episode, map);
IF lumpnum < 0 THEN
    GVL_Doom.sError := 'P_SetupLevel: this WAD does not have this level';
    RETURN;
END_IF
GVL_Doom.leveltime := 0;
// note: most of this ordering is important
P_LoadBlockMap(lumpnum + GVL_DoomC.ML_BLOCKMAP);
P_LoadVertexes(lumpnum + GVL_DoomC.ML_VERTEXES);
P_LoadSectors(lumpnum + GVL_DoomC.ML_SECTORS);
P_LoadSideDefs(lumpnum + GVL_DoomC.ML_SIDEDEFS);
P_LoadLineDefs(lumpnum + GVL_DoomC.ML_LINEDEFS);
P_LoadSubsectors(lumpnum + GVL_DoomC.ML_SSECTORS);
P_LoadNodes(lumpnum + GVL_DoomC.ML_NODES);
P_LoadSegs(lumpnum + GVL_DoomC.ML_SEGS);
P_GroupLines();
P_LoadReject(lumpnum + GVL_DoomC.ML_REJECT);
GVL_Doom.bodyqueslot := 0;
GVL_Doom.numdeathmatchstarts := 0;
P_LoadThings(lumpnum + GVL_DoomC.ML_THINGS);
// if deathmatch, randomly spawn the active players
IF GVL_Doom.deathmatch <> 0 THEN
    FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
        IF GVL_Doom.arxPlayeringame[i] THEN
            GVL_Doom.arPlayers[i].mo := 0;
            GVL_Doom.fbGame.G_DeathMatchSpawnPlayer(i);
        END_IF
    END_FOR
END_IF
// clear special respawning que
GVL_Doom.iquetail := 0;
GVL_Doom.iquehead := GVL_Doom.iquetail;
// set up world state
GVL_Doom.fbSpecials.P_SpawnSpecials();
// tell the display
GVL_Doom.fbEngine.D_LevelReady();
''', None),
("method", "P_Init", '''METHOD P_Init
''', '''GVL_Doom.fbSwitches.P_InitSwitchList();
GVL_Doom.fbSpecials.P_InitPicAnims();
''', None),
("method", "P_LoadBlockMap", '''METHOD P_LoadBlockMap
VAR_INPUT
    lump : DINT;
END_VAR
VAR
    pT1 : POINTER TO BYTE;
    pT2 : POINTER TO BYTE;
END_VAR
''', '''pT1 := GVL_Doom.fbFiles.W_LumpData(lump);
pT2 := ADR(pT1^);
GVL_Doom.blockmaplump := ADR(pT2^);
GVL_Doom.blockmap := ADR(GVL_Doom.blockmaplump[4]);
// Read the header
GVL_Doom.bmaporgx := INT_TO_DINT(GVL_Doom.blockmaplump[0]) * GVL_DoomC.FRACUNIT;
GVL_Doom.bmaporgy := INT_TO_DINT(GVL_Doom.blockmaplump[1]) * GVL_DoomC.FRACUNIT;
GVL_Doom.bmapwidth := INT_TO_DINT(GVL_Doom.blockmaplump[2]);
GVL_Doom.bmapheight := INT_TO_DINT(GVL_Doom.blockmaplump[3]);
// Clear out mobj chains
GVL_Doom.fbMemory.Take(GVL_Doom.bmapwidth * GVL_Doom.bmapheight * 8);
GVL_Doom.blocklinks := ADR(GVL_Doom.pTaken^);
''', None),
("method", "P_LoadReject", '''// The table of which sectors can see each other. When it is too short,
// the missing part is filled like vanilla DOOM did by accident
METHOD P_LoadReject
VAR_INPUT
    lumpnum : DINT;
END_VAR
VAR
    i : DINT;
    minlength : DINT;
    lumplen : DINT;
    data : POINTER TO BYTE;
    padvalue : DWORD;
END_VAR
''', '''// Calculate the size that the REJECT lump *should* be.
minlength := (GVL_Doom.numsectors * GVL_Doom.numsectors + 7) / 8;
lumplen := GVL_Doom.fbFiles.W_LumpLength(lumpnum);
GVL_Doom.rejectmatrix := GVL_Doom.fbFiles.W_LumpData(lumpnum);
IF lumplen >= minlength THEN
    RETURN;
END_IF
data := GVL_Doom.rejectmatrix;
GVL_Doom.fbMemory.Take(minlength);
GVL_Doom.rejectmatrix := ADR(GVL_Doom.pTaken^);
FOR i := 0 TO lumplen - 1 DO
    GVL_Doom.rejectmatrix[i] := data[i];
END_FOR
FOR i := 0 TO minlength - lumplen - 1 DO
    CASE i / 4 OF
        0:
            // Size
            padvalue := DINT_TO_DWORD((GVL_Doom.totallines * 4 + 3) / 4 * 4 + 24);
        2:
            // PU_LEVEL
            padvalue := 16#32;
        3:
            // DOOM_CONST_ZONEID
            padvalue := 16#1D4A11;
    ELSE
        padvalue := 0;
    END_CASE
    GVL_Doom.rejectmatrix[lumplen + i] := DINT_TO_BYTE(DWORD_TO_DINT(SHR(padvalue, i MOD 4 * 8)));
END_FOR
''', None),
("fb", "FB_DoomLifts", '''// Lifts.
// Translated from id Software's p_plats.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomLifts
''', '''
''', None),
("method", "T_PlatRaise", '''// Move a plat up and down
METHOD T_PlatRaise
VAR_INPUT
    plat : POINTER TO plat_t;
END_VAR
VAR
    res : DINT;
END_VAR
''', '''CASE plat^.status OF
    0: // up
        res := GVL_Doom.fbFloors.T_MovePlane(plat^.sector, plat^.speed, plat^.high, plat^.xCrush, 0, 1);
        IF (GVL_Doom.leveltime MOD 8 = 0) AND ((plat^.kind = GVL_DoomC.RAISE_AND_CHANGE) OR (plat^.kind = GVL_DoomC.RAISE_TO_NEAREST_AND_CHANGE)) THEN
            GVL_Doom.fbSounds.S_StartSound(ADR(plat^.sector^.soundorg), GVL_DoomC.SFX_STNMOV);
        END_IF
        IF res = GVL_DoomC.CRUSHED AND_THEN NOT plat^.xCrush THEN
            plat^.count := plat^.wait;
            plat^.status := GVL_DoomC.DOWN;
            GVL_Doom.fbSounds.S_StartSound(ADR(plat^.sector^.soundorg), GVL_DoomC.SFX_PSTART);
        ELSE
            IF res = GVL_DoomC.PASTDEST THEN
                plat^.count := plat^.wait;
                plat^.status := GVL_DoomC.WAITING;
                GVL_Doom.fbSounds.S_StartSound(ADR(plat^.sector^.soundorg), GVL_DoomC.SFX_PSTOP);
                CASE plat^.kind OF
                    4, 1: // BLAZE_DWUS, DOWN_WAIT_UP_STAY
                        P_RemoveActivePlat(plat);
                    2, 3: // RAISE_AND_CHANGE, RAISE_TO_NEAREST_AND_CHANGE
                        P_RemoveActivePlat(plat);
                END_CASE
            END_IF
        END_IF
    1: // down
        res := GVL_Doom.fbFloors.T_MovePlane(plat^.sector, plat^.speed, plat^.low, FALSE, 0, -1);
        IF res = GVL_DoomC.PASTDEST THEN
            plat^.count := plat^.wait;
            plat^.status := GVL_DoomC.WAITING;
            GVL_Doom.fbSounds.S_StartSound(ADR(plat^.sector^.soundorg), GVL_DoomC.SFX_PSTOP);
        END_IF
    2: // waiting
        plat^.count := plat^.count - 1;
        IF plat^.count = 0 THEN
            IF plat^.sector^.floorheight = plat^.low THEN
                plat^.status := GVL_DoomC.UP;
            ELSE
                plat^.status := GVL_DoomC.DOWN;
            END_IF
            GVL_Doom.fbSounds.S_StartSound(ADR(plat^.sector^.soundorg), GVL_DoomC.SFX_PSTART);
        END_IF
    3: // IN_STASIS
        ;
END_CASE
''', None),
("method", "EV_DoPlat", '''// Do Platforms
// "amount" is only used for SOME platforms.
METHOD EV_DoPlat : DINT
VAR_INPUT
    line : POINTER TO line_t;
    kind : DINT;
    amount : DINT;
END_VAR
VAR
    plat : POINTER TO plat_t;
    secnum : DINT;
    rtn : DINT;
    sec : POINTER TO sector_t;
END_VAR
''', '''secnum := -1;
rtn := 0;
// Activate all <type> plats that are IN_STASIS
CASE kind OF
    0: // PERPETUAL_RAISE
        P_ActivateInStasis(INT_TO_DINT(line^.tag));
END_CASE
WHILE TRUE DO
    secnum := GVL_Doom.fbSpecials.P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    sec := ADR(GVL_Doom.sectors[secnum]);
    IF sec^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    // Find lowest & highest floors around sector
    rtn := 1;
    GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(plat_t)));
    plat := ADR(GVL_Doom.pTaken^);
    GVL_Doom.fbThinkers.P_AddThinker(ADR(plat^.thinker));
    plat^.kind := kind;
    plat^.sector := sec;
    plat^.sector^.specialdata := ADR(plat^);
    plat^.thinker.func := GVL_DoomC.F_T_PLAT_RAISE;
    plat^.xCrush := FALSE;
    plat^.tag := INT_TO_DINT(line^.tag);
    CASE kind OF
        3: // RAISE_TO_NEAREST_AND_CHANGE
            plat^.speed := GVL_DoomC.PLATSPEED / 2;
            sec^.floorpic := GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].sector^.floorpic;
            plat^.high := GVL_Doom.fbSpecials.P_FindNextHighestFloor(sec, sec^.floorheight);
            plat^.wait := 0;
            plat^.status := GVL_DoomC.UP;
            // NO MORE DAMAGE, IF APPLICABLE
            sec^.special := 0;
            GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_STNMOV);
        2: // RAISE_AND_CHANGE
            plat^.speed := GVL_DoomC.PLATSPEED / 2;
            sec^.floorpic := GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].sector^.floorpic;
            plat^.high := sec^.floorheight + amount * GVL_DoomC.FRACUNIT;
            plat^.wait := 0;
            plat^.status := GVL_DoomC.UP;
            GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_STNMOV);
        1: // DOWN_WAIT_UP_STAY
            plat^.speed := GVL_DoomC.PLATSPEED * 4;
            plat^.low := GVL_Doom.fbSpecials.P_FindLowestFloorSurrounding(sec);
            IF plat^.low > sec^.floorheight THEN
                plat^.low := sec^.floorheight;
            END_IF
            plat^.high := sec^.floorheight;
            plat^.wait := GVL_DoomC.TICRATE * GVL_DoomC.PLATWAIT;
            plat^.status := GVL_DoomC.DOWN;
            GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_PSTART);
        4: // BLAZE_DWUS
            plat^.speed := GVL_DoomC.PLATSPEED * 8;
            plat^.low := GVL_Doom.fbSpecials.P_FindLowestFloorSurrounding(sec);
            IF plat^.low > sec^.floorheight THEN
                plat^.low := sec^.floorheight;
            END_IF
            plat^.high := sec^.floorheight;
            plat^.wait := GVL_DoomC.TICRATE * GVL_DoomC.PLATWAIT;
            plat^.status := GVL_DoomC.DOWN;
            GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_PSTART);
        0: // PERPETUAL_RAISE
            plat^.speed := GVL_DoomC.PLATSPEED;
            plat^.low := GVL_Doom.fbSpecials.P_FindLowestFloorSurrounding(sec);
            IF plat^.low > sec^.floorheight THEN
                plat^.low := sec^.floorheight;
            END_IF
            plat^.high := GVL_Doom.fbSpecials.P_FindHighestFloorSurrounding(sec);
            IF plat^.high < sec^.floorheight THEN
                plat^.high := sec^.floorheight;
            END_IF
            plat^.wait := GVL_DoomC.TICRATE * GVL_DoomC.PLATWAIT;
            plat^.status := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 1);
            GVL_Doom.fbSounds.S_StartSound(ADR(sec^.soundorg), GVL_DoomC.SFX_PSTART);
    END_CASE
    P_AddActivePlat(plat);
END_WHILE
EV_DoPlat := rtn;
''', "DINT"),
("method", "P_ActivateInStasis", '''METHOD P_ActivateInStasis
VAR_INPUT
    tag : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXPLATS - 1 DO
    IF GVL_Doom.arActiveplats[i] <> 0 AND_THEN GVL_Doom.arActiveplats[i]^.tag = tag AND_THEN GVL_Doom.arActiveplats[i]^.status = GVL_DoomC.IN_STASIS THEN
        GVL_Doom.arActiveplats[i]^.status := GVL_Doom.arActiveplats[i]^.oldstatus;
        GVL_Doom.arActiveplats[i]^.thinker.func := GVL_DoomC.F_T_PLAT_RAISE;
    END_IF
END_FOR
''', None),
("method", "EV_StopPlat", '''METHOD EV_StopPlat
VAR_INPUT
    line : POINTER TO line_t;
END_VAR
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO GVL_DoomC.MAXPLATS - 1 DO
    IF GVL_Doom.arActiveplats[j] <> 0 AND_THEN GVL_Doom.arActiveplats[j]^.status <> GVL_DoomC.IN_STASIS AND_THEN GVL_Doom.arActiveplats[j]^.tag = INT_TO_DINT(line^.tag) THEN
        GVL_Doom.arActiveplats[j]^.oldstatus := GVL_Doom.arActiveplats[j]^.status;
        GVL_Doom.arActiveplats[j]^.status := GVL_DoomC.IN_STASIS;
        GVL_Doom.arActiveplats[j]^.thinker.func := 0;
    END_IF
END_FOR
''', None),
("method", "P_AddActivePlat", '''METHOD P_AddActivePlat
VAR_INPUT
    plat : POINTER TO plat_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXPLATS - 1 DO
    IF GVL_Doom.arActiveplats[i] = 0 THEN
        GVL_Doom.arActiveplats[i] := plat;
        RETURN;
    END_IF
END_FOR
GVL_Doom.sError := 'P_AddActivePlat: no more plats!';
''', None),
("method", "P_RemoveActivePlat", '''METHOD P_RemoveActivePlat
VAR_INPUT
    plat : POINTER TO plat_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXPLATS - 1 DO
    IF plat = GVL_Doom.arActiveplats[i] THEN
        GVL_Doom.arActiveplats[i]^.sector^.specialdata := 0;
        GVL_Doom.fbThinkers.P_RemoveThinker(ADR(GVL_Doom.arActiveplats[i]^.thinker));
        GVL_Doom.arActiveplats[i] := 0;
        RETURN;
    END_IF
END_FOR
GVL_Doom.sError := 'P_RemoveActivePlat: can$'t find plat!';
''', None),
("fb", "FB_DoomLights", '''// Flashing and glowing lights.
// Translated from id Software's p_lights.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomLights
''', '''
''', None),
("method", "T_FireFlicker", '''// FIRELIGHT FLICKER
METHOD T_FireFlicker
VAR_INPUT
    flick : POINTER TO fireflicker_t;
END_VAR
VAR
    amount : DINT;
END_VAR
''', '''flick^.count := flick^.count - 1;
IF flick^.count <> 0 THEN
    RETURN;
END_IF
amount := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3) * 16;
IF INT_TO_DINT(flick^.sector^.lightlevel) - amount < flick^.minlight THEN
    flick^.sector^.lightlevel := DINT_TO_INT(flick^.minlight);
ELSE
    flick^.sector^.lightlevel := DINT_TO_INT(flick^.maxlight - amount);
END_IF
flick^.count := 4;
''', None),
("method", "P_SpawnFireFlicker", '''METHOD P_SpawnFireFlicker
VAR_INPUT
    sector : POINTER TO sector_t;
END_VAR
VAR
    flick : POINTER TO fireflicker_t;
END_VAR
''', '''// Note that we are resetting sector attributes.
// Nothing special about it during gameplay.
sector^.special := 0;
GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(fireflicker_t)));
flick := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(flick^.thinker));
flick^.thinker.func := GVL_DoomC.F_T_FIRE_FLICKER;
flick^.sector := sector;
flick^.maxlight := INT_TO_DINT(sector^.lightlevel);
flick^.minlight := GVL_Doom.fbSpecials.P_FindMinSurroundingLight(sector, INT_TO_DINT(sector^.lightlevel)) + 16;
flick^.count := 4;
''', None),
("method", "T_LightFlash", '''// BROKEN LIGHT FLASHING
// Do flashing lights.
METHOD T_LightFlash
VAR_INPUT
    flash : POINTER TO lightflash_t;
END_VAR
''', '''flash^.count := flash^.count - 1;
IF flash^.count <> 0 THEN
    RETURN;
END_IF
IF INT_TO_DINT(flash^.sector^.lightlevel) = flash^.maxlight THEN
    flash^.sector^.lightlevel := DINT_TO_INT(flash^.minlight);
    flash^.count := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND DINT_TO_DWORD(flash^.mintime)) + 1;
ELSE
    flash^.sector^.lightlevel := DINT_TO_INT(flash^.maxlight);
    flash^.count := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND DINT_TO_DWORD(flash^.maxtime)) + 1;
END_IF
''', None),
("method", "P_SpawnLightFlash", '''// After the map has been loaded, scan each sector
// for specials that spawn thinkers
METHOD P_SpawnLightFlash
VAR_INPUT
    sector : POINTER TO sector_t;
END_VAR
VAR
    flash : POINTER TO lightflash_t;
END_VAR
''', '''// nothing special about it during gameplay
sector^.special := 0;
GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(lightflash_t)));
flash := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(flash^.thinker));
flash^.thinker.func := GVL_DoomC.F_T_LIGHT_FLASH;
flash^.sector := sector;
flash^.maxlight := INT_TO_DINT(sector^.lightlevel);
flash^.minlight := GVL_Doom.fbSpecials.P_FindMinSurroundingLight(sector, INT_TO_DINT(sector^.lightlevel));
flash^.maxtime := 64;
flash^.mintime := 7;
flash^.count := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND DINT_TO_DWORD(flash^.maxtime)) + 1;
''', None),
("method", "T_StrobeFlash", '''// STROBE LIGHT FLASHING
METHOD T_StrobeFlash
VAR_INPUT
    flash : POINTER TO strobe_t;
END_VAR
''', '''flash^.count := flash^.count - 1;
IF flash^.count <> 0 THEN
    RETURN;
END_IF
IF INT_TO_DINT(flash^.sector^.lightlevel) = flash^.minlight THEN
    flash^.sector^.lightlevel := DINT_TO_INT(flash^.maxlight);
    flash^.count := flash^.brighttime;
ELSE
    flash^.sector^.lightlevel := DINT_TO_INT(flash^.minlight);
    flash^.count := flash^.darktime;
END_IF
''', None),
("method", "P_SpawnStrobeFlash", '''// After the map has been loaded, scan each sector
// for specials that spawn thinkers
METHOD P_SpawnStrobeFlash
VAR_INPUT
    sector : POINTER TO sector_t;
    fastOrSlow : DINT;
    inSync : DINT;
END_VAR
VAR
    flash : POINTER TO strobe_t;
END_VAR
''', '''GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(strobe_t)));
flash := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(flash^.thinker));
flash^.sector := sector;
flash^.darktime := fastOrSlow;
flash^.brighttime := GVL_DoomC.STROBEBRIGHT;
flash^.thinker.func := GVL_DoomC.F_T_STROBE_FLASH;
flash^.maxlight := INT_TO_DINT(sector^.lightlevel);
flash^.minlight := GVL_Doom.fbSpecials.P_FindMinSurroundingLight(sector, INT_TO_DINT(sector^.lightlevel));
IF flash^.minlight = flash^.maxlight THEN
    flash^.minlight := 0;
END_IF
// nothing special about it during gameplay
sector^.special := 0;
IF inSync = 0 THEN
    flash^.count := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 7) + 1;
ELSE
    flash^.count := 1;
END_IF
''', None),
("method", "EV_StartLightStrobing", '''// Start strobing lights (usually from a trigger)
METHOD EV_StartLightStrobing
VAR_INPUT
    line : POINTER TO line_t;
END_VAR
VAR
    secnum : DINT;
    sec : POINTER TO sector_t;
END_VAR
''', '''secnum := -1;
WHILE TRUE DO
    secnum := GVL_Doom.fbSpecials.P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    sec := ADR(GVL_Doom.sectors[secnum]);
    IF sec^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    P_SpawnStrobeFlash(sec, GVL_DoomC.SLOWDARK, 0);
END_WHILE
''', None),
("method", "EV_TurnTagLightsOff", '''// TURN LINE'S TAG LIGHTS OFF
METHOD EV_TurnTagLightsOff
VAR_INPUT
    line : POINTER TO line_t;
END_VAR
VAR
    i : DINT;
    j : DINT;
    min1 : DINT;
    sector : POINTER TO sector_t;
    tsec : POINTER TO sector_t;
    templine : POINTER TO line_t;
END_VAR
''', '''sector := GVL_Doom.sectors;
j := 0;
WHILE j < GVL_Doom.numsectors DO
    IF INT_TO_DINT(sector^.tag) = INT_TO_DINT(line^.tag) THEN
        min1 := INT_TO_DINT(sector^.lightlevel);
        i := 0;
        WHILE i < sector^.linecount DO
            templine := sector^.lines[i];
            tsec := GVL_Doom.fbSpecials.getNextSector(templine, sector);
            IF tsec = 0 THEN
                i := i + 1;
                CONTINUE;
            END_IF
            IF INT_TO_DINT(tsec^.lightlevel) < min1 THEN
                min1 := INT_TO_DINT(tsec^.lightlevel);
            END_IF
            i := i + 1;
        END_WHILE
        sector^.lightlevel := DINT_TO_INT(min1);
    END_IF
    j := j + 1;
    sector := ADR(sector[1]);
END_WHILE
''', None),
("method", "EV_LightTurnOn", '''// TURN LINE'S TAG LIGHTS ON
METHOD EV_LightTurnOn
VAR_INPUT
    line : POINTER TO line_t;
    bright : DINT;
END_VAR
VAR
    i : DINT;
    j : DINT;
    sector : POINTER TO sector_t;
    temp : POINTER TO sector_t;
    templine : POINTER TO line_t;
END_VAR
''', '''sector := GVL_Doom.sectors;
i := 0;
WHILE i < GVL_Doom.numsectors DO
    IF INT_TO_DINT(sector^.tag) = INT_TO_DINT(line^.tag) THEN
        // bright = 0 means to search
        // for highest light level
        // surrounding sector
        IF bright = 0 THEN
            j := 0;
            WHILE j < sector^.linecount DO
                templine := sector^.lines[j];
                temp := GVL_Doom.fbSpecials.getNextSector(templine, sector);
                IF temp = 0 THEN
                    j := j + 1;
                    CONTINUE;
                END_IF
                IF INT_TO_DINT(temp^.lightlevel) > bright THEN
                    bright := INT_TO_DINT(temp^.lightlevel);
                END_IF
                j := j + 1;
            END_WHILE
        END_IF
        sector^.lightlevel := DINT_TO_INT(bright);
    END_IF
    i := i + 1;
    sector := ADR(sector[1]);
END_WHILE
''', None),
("method", "T_Glow", '''// Spawn glowing light
METHOD T_Glow
VAR_INPUT
    g : POINTER TO glow_t;
END_VAR
''', '''CASE g^.direction OF
    -1:
        // DOWN
        g^.sector^.lightlevel := DINT_TO_INT(INT_TO_DINT(g^.sector^.lightlevel) - GVL_DoomC.GLOWSPEED);
        IF INT_TO_DINT(g^.sector^.lightlevel) <= g^.minlight THEN
            g^.sector^.lightlevel := DINT_TO_INT(INT_TO_DINT(g^.sector^.lightlevel) + GVL_DoomC.GLOWSPEED);
            g^.direction := 1;
        END_IF
    1:
        // UP
        g^.sector^.lightlevel := DINT_TO_INT(INT_TO_DINT(g^.sector^.lightlevel) + GVL_DoomC.GLOWSPEED);
        IF INT_TO_DINT(g^.sector^.lightlevel) >= g^.maxlight THEN
            g^.sector^.lightlevel := DINT_TO_INT(INT_TO_DINT(g^.sector^.lightlevel) - GVL_DoomC.GLOWSPEED);
            g^.direction := -1;
        END_IF
END_CASE
''', None),
("method", "P_SpawnGlowingLight", '''METHOD P_SpawnGlowingLight
VAR_INPUT
    sector : POINTER TO sector_t;
END_VAR
VAR
    g : POINTER TO glow_t;
END_VAR
''', '''GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(glow_t)));
g := ADR(GVL_Doom.pTaken^);
GVL_Doom.fbThinkers.P_AddThinker(ADR(g^.thinker));
g^.sector := sector;
g^.minlight := GVL_Doom.fbSpecials.P_FindMinSurroundingLight(sector, INT_TO_DINT(sector^.lightlevel));
g^.maxlight := INT_TO_DINT(sector^.lightlevel);
g^.thinker.func := GVL_DoomC.F_T_GLOW;
g^.direction := -1;
sector^.special := 0;
''', None),
("fb", "FB_DoomMap", '''// The automap. Translated from id Software's am_map.c (GPL version 2).
// Sizes: 65536 = one map unit or one pixel.
FUNCTION_BLOCK FB_DoomMap
VAR CONSTANT
    MAP_HEIGHT : DINT := 168;
    PLAYER_SIZE : DINT := 2097152; // 32 map units
    SHAPE_PLAYER : DINT := 0; // lines in arnShape
    SHAPE_CHEATER : DINT := 7;
    SHAPE_THING : DINT := 23;
    SHAPE_END : DINT := 26;
    NOWHERE : DINT := 2147483647;
END_VAR
VAR
    pLink : POINTER TO ST_DoomLink;
    pDraw : POINTER TO FB_DoomDraw;
    pScreen : POINTER TO BYTE;
    // ---- the level
    nLevel : DINT;
    nEpisode : DINT := -1; // where the map was opened the last time
    nMap : DINT := -1;
    pLines : POINTER TO ST_MapLine;
    pVertex : POINTER TO INT;
    pBlocks : POINTER TO INT;
    nMinX : DINT;
    nMinY : DINT;
    nMaxX : DINT;
    nMaxY : DINT;
    // ---- the part that is shown
    xStarted : BOOL;
    nLeft : DINT;
    nBottom : DINT;
    nWidth : DINT;
    nHeight : DINT;
    nScale : DINT := 13107; // map units to pixels
    nUnscale : DINT; // pixels to map units
    nMinScale : DINT;
    nMaxScale : DINT;
    nZoom : DINT := 65536; // per game step
    nUnzoom : DINT := 65536;
    nPanX : DINT;
    nPanY : DINT;
    nSeenX : DINT; // the player, the last time
    nSeenY : DINT;
    xBig : BOOL; // the whole level
    nOldLeft : DINT;
    nOldBottom : DINT;
    nOldWidth : DINT;
    nOldHeight : DINT;
    // ---- choices
    xFollow : BOOL := TRUE;
    xGrid : BOOL;
    nCheat : DINT; // 1 = all walls, 2 = everything
    nCheatLetters : DINT;
    arnMarkX : ARRAY[0..9] OF DINT;
    arnMarkY : ARRAY[0..9] OF DINT;
    nMark : DINT;
    // ---- the line being drawn
    nX1 : DINT;
    nY1 : DINT;
    nX2 : DINT;
    nY2 : DINT;
    arnShape : ARRAY[0..103] OF DINT := [
        -1048576, 0, 1198372, 0, 1198372, 0, 599186, 299593,
        1198372, 0, 599186, -299593, -1048576, 0, -1348168, 299593,
        -1048576, 0, -1348168, -299593, -748983, 0, -1048576, 299593,
        -748983, 0, -1048576, -299593,
        -1048576, 0, 1198372, 0, 1198372, 0, 599186, 199728,
        1198372, 0, 599186, -199728, -1048576, 0, -1348168, 199728,
        -1048576, 0, -1348168, -199728, -748983, 0, -1048576, 199728,
        -748983, 0, -1048576, -199728, -599186, 0, -599186, -199728,
        -599186, -199728, -399458, -199728, -399458, -199728, -399458, 299593,
        -199728, 0, -199728, -199728, -199728, -199728, 0, -199728,
        0, -199728, 0, 299593, 199728, 299593, 199728, -171196,
        199728, -171196, 237177, -208645, 237177, -208645, 319565, -171196,
        -32768, -45875, 65536, 0, 65536, 0, -32768, 45875,
        -32768, 45875, -32768, -45875];
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
    pDrawer : POINTER TO FB_DoomDraw;
END_VAR
''', '''pLink := pShared;
pDraw := pDrawer;
pScreen := pLink^.pScreen;
''', None),
("method", "ToMap", '''// ---- pixels to map units
METHOD PRIVATE ToMap : DINT
VAR_INPUT
    nPixels : DINT;
END_VAR
''', '''ToMap := DoomMul(nPixels * 65536, nUnscale);
''', "DINT"),
("method", "ToPixels", '''// ---- map units to pixels
METHOD PRIVATE ToPixels : DINT
VAR_INPUT
    nUnits : DINT;
END_VAR
''', '''ToPixels := DoomShr(DoomMul(nUnits, nScale), 16);
''', "DINT"),
("method", "LoadLevel", '''// ---- find the lines of the level
METHOD PRIVATE LoadLevel
VAR
    n : DINT;
END_VAR
''', '''n := pDraw^.Number(ADR(pLink^.arMapName));
IF n >= 0 THEN
    pLines := ADR(pLink^.pWad[pDraw^.Position(n + 2)]);
    pVertex := ADR(pLink^.pWad[pDraw^.Position(n + 4)]);
    pBlocks := ADR(pLink^.pWad[pDraw^.Position(n + 10)]);
    nLevel := pLink^.nLevel;
END_IF
''', None),
("method", "Measure", '''// ---- the first time in a level: how big is it?
METHOD PRIVATE Measure
VAR
    i : DINT;
    n : DINT;
    pSize : POINTER TO DINT;
END_VAR
''', '''ClearMarks();
nMinX := NOWHERE;
nMinY := NOWHERE;
nMaxX := -NOWHERE;
nMaxY := -NOWHERE;
n := pDraw^.Number(ADR(pLink^.arMapName)) + 4;
pSize := ADR(pLink^.pWad[pLink^.nLumpTable + n * 16 + 4]);
FOR i := 0 TO pSize^ / 4 - 1 DO
    n := INT_TO_DINT(pVertex[i * 2]) * 65536;
    IF n < nMinX THEN
        nMinX := n;
    ELSIF n > nMaxX THEN
        nMaxX := n;
    END_IF
    n := INT_TO_DINT(pVertex[i * 2 + 1]) * 65536;
    IF n < nMinY THEN
        nMinY := n;
    ELSIF n > nMaxY THEN
        nMaxY := n;
    END_IF
END_FOR
i := DoomDiv(20971520, nMaxX - nMinX); // 320 pixels
n := DoomDiv(11010048, nMaxY - nMinY); // 168 pixels
nMinScale := MIN(i, n);
nMaxScale := DoomDiv(11010048, PLAYER_SIZE);
nScale := DoomDiv(nMinScale, 45875); // 0.7
IF nScale > nMaxScale THEN
    nScale := nMinScale;
END_IF
nUnscale := DoomDiv(65536, nScale);
''', None),
("method", "ClearMarks", '''METHOD PRIVATE ClearMarks
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO 9 DO
    arnMarkX[i] := -1; // not used
END_FOR
nMark := 0;
''', None),
("method", "Start", '''// ---- open the map
METHOD PRIVATE Start
''', '''LoadLevel();
xStarted := TRUE;
IF (nEpisode <> pLink^.nEpisode) OR (nMap <> pLink^.nMap) THEN
    nEpisode := pLink^.nEpisode;
    nMap := pLink^.nMap;
    Measure();
END_IF
pLink^.nMapActive := 1;
nSeenX := NOWHERE;
nPanX := 0;
nPanY := 0;
nZoom := 65536;
nUnzoom := 65536;
nWidth := ToMap(320);
nHeight := ToMap(MAP_HEIGHT);
nLeft := pLink^.nX - nWidth / 2;
nBottom := pLink^.nY - nHeight / 2;
Pan();
nOldLeft := nLeft;
nOldBottom := nBottom;
nOldWidth := nWidth;
nOldHeight := nHeight;
''', None),
("method", "Pan", '''// ---- move the map, but not away from the level
METHOD PRIVATE Pan
''', '''IF (nPanX <> 0) OR (nPanY <> 0) THEN
    xFollow := FALSE;
    nSeenX := NOWHERE;
END_IF
nLeft := nLeft + nPanX;
nBottom := nBottom + nPanY;
IF nLeft + nWidth / 2 > nMaxX THEN
    nLeft := nMaxX - nWidth / 2;
ELSIF nLeft + nWidth / 2 < nMinX THEN
    nLeft := nMinX - nWidth / 2;
END_IF
IF nBottom + nHeight / 2 > nMaxY THEN
    nBottom := nMaxY - nHeight / 2;
ELSIF nBottom + nHeight / 2 < nMinY THEN
    nBottom := nMinY - nHeight / 2;
END_IF
''', None),
("method", "SetScale", '''// ---- another scale, the middle stays where it is
METHOD PRIVATE SetScale
VAR_INPUT
    nNew : DINT;
END_VAR
''', '''nScale := nNew;
nUnscale := DoomDiv(65536, nScale);
nLeft := nLeft + nWidth / 2;
nBottom := nBottom + nHeight / 2;
nWidth := ToMap(320);
nHeight := ToMap(MAP_HEIGHT);
nLeft := nLeft - nWidth / 2;
nBottom := nBottom - nHeight / 2;
''', None),
("method", "SwitchBig", '''// ---- show the whole level, or go back
METHOD PRIVATE SwitchBig
''', '''xBig := NOT xBig;
IF xBig THEN
    nOldLeft := nLeft;
    nOldBottom := nBottom;
    nOldWidth := nWidth;
    nOldHeight := nHeight;
    SetScale(nMinScale);
ELSE
    nWidth := nOldWidth;
    nHeight := nOldHeight;
    IF xFollow THEN
        nLeft := pLink^.nX - nWidth / 2;
        nBottom := pLink^.nY - nHeight / 2;
    ELSE
        nLeft := nOldLeft;
        nBottom := nOldBottom;
    END_IF
    nScale := DoomDiv(20971520, nWidth);
    nUnscale := DoomDiv(65536, nScale);
END_IF
''', None),
("method", "Key", '''// ---- a key went down. TRUE = the map used it
METHOD Key : BOOL
VAR_INPUT
    nKey : DINT;
    nTyped : DINT;
END_VAR
VAR
    n : DINT;
    sMark : STRING(20) := 'Marked Spot 0';
    sCheat : STRING(4) := 'iddt';
END_VAR
''', '''IF pLink^.nMapActive = 0 THEN
    Key := nKey = 9;
    IF Key THEN
        Start();
        pLink^.nViewActive := 0;
    END_IF
    RETURN;
END_IF
IF NOT xStarted THEN
    Start();
END_IF

Key := TRUE;
CASE nKey OF
    174: // right
        Key := NOT xFollow;
        IF Key THEN
            nPanX := ToMap(4);
        END_IF
    172: // left
        Key := NOT xFollow;
        IF Key THEN
            nPanX := -ToMap(4);
        END_IF
    173: // up
        Key := NOT xFollow;
        IF Key THEN
            nPanY := ToMap(4);
        END_IF
    175: // down
        Key := NOT xFollow;
        IF Key THEN
            nPanY := -ToMap(4);
        END_IF
    45: // -
        nZoom := 64250;
        nUnzoom := 66846;
    61: // =
        nZoom := 66846;
        nUnzoom := 64250;
    9: // Tab
        xBig := FALSE;
        pLink^.nViewActive := 1;
        pLink^.nMapActive := 0;
    48: // 0
        SwitchBig();
    102: // f
        xFollow := NOT xFollow;
        nSeenX := NOWHERE;
        IF xFollow THEN
            n := DoomSay(pLink, 'Follow Mode ON');
        ELSE
            n := DoomSay(pLink, 'Follow Mode OFF');
        END_IF
    103: // g
        xGrid := NOT xGrid;
        IF xGrid THEN
            n := DoomSay(pLink, 'Grid ON');
        ELSE
            n := DoomSay(pLink, 'Grid OFF');
        END_IF
    109: // m
        sMark[12] := DINT_TO_BYTE(48 + nMark);
        n := DoomSay(pLink, sMark);
        arnMarkX[nMark] := nLeft + nWidth / 2;
        arnMarkY[nMark] := nBottom + nHeight / 2;
        nMark := (nMark + 1) MOD 10;
    99: // c
        ClearMarks();
        n := DoomSay(pLink, 'All Marks Cleared');
ELSE
    Key := FALSE;
END_CASE

// Typing iddt shows more
IF BYTE_TO_DINT(sCheat[nCheatLetters]) = nTyped THEN
    nCheatLetters := nCheatLetters + 1;
    IF nCheatLetters = 4 THEN
        nCheatLetters := 0;
        nCheat := (nCheat + 1) MOD 3;
        Key := FALSE;
    END_IF
ELSE
    nCheatLetters := 0;
END_IF
''', "BOOL"),
("method", "KeyUp", '''METHOD KeyUp
VAR_INPUT
    nKey : DINT;
END_VAR
''', '''IF pLink^.nMapActive = 0 THEN
    RETURN;
END_IF
IF NOT xFollow AND ((nKey = 172) OR (nKey = 174)) THEN
    nPanX := 0;
ELSIF NOT xFollow AND ((nKey = 173) OR (nKey = 175)) THEN
    nPanY := 0;
ELSIF (nKey = 45) OR (nKey = 61) THEN
    nZoom := 65536;
    nUnzoom := 65536;
END_IF
''', None),
("method", "Tick", '''// ---- after every step of the game
METHOD Tick
VAR
    n : DINT;
END_VAR
''', '''IF pLink^.nMapActive = 0 THEN
    RETURN;
END_IF
IF NOT xStarted THEN
    Start(); // after a new download
END_IF
IF xFollow AND ((nSeenX <> pLink^.nX) OR (nSeenY <> pLink^.nY)) THEN
    nLeft := ToMap(ToPixels(pLink^.nX)) - nWidth / 2;
    nBottom := ToMap(ToPixels(pLink^.nY)) - nHeight / 2;
    nSeenX := pLink^.nX;
    nSeenY := pLink^.nY;
END_IF
IF nUnzoom <> 65536 THEN
    n := DoomMul(nScale, nZoom);
    n := LIMIT(nMinScale, n, nMaxScale);
    SetScale(n);
END_IF
IF (nPanX <> 0) OR (nPanY <> 0) THEN
    Pan();
END_IF
''', None),
("method", "Draw", '''// ---- draw everything
METHOD Draw
VAR
    i : DINT;
    n : DINT;
    pClear : POINTER TO LWORD;
END_VAR
''', '''IF NOT xStarted THEN
    Start();
END_IF
IF nLevel <> pLink^.nLevel THEN
    LoadLevel();
END_IF
pClear := ADR(pScreen^);
FOR i := 0 TO MAP_HEIGHT * 40 - 1 DO
    pClear[i] := 0;
END_FOR
IF xGrid THEN
    DrawGrid();
END_IF
DrawWalls();
IF nCheat > 0 THEN
    DrawShape(SHAPE_CHEATER, SHAPE_THING, 65536, pLink^.dwAngle, 209, pLink^.nX, pLink^.nY);
ELSE
    DrawShape(SHAPE_PLAYER, SHAPE_CHEATER, 65536, pLink^.dwAngle, 209, pLink^.nX, pLink^.nY);
END_IF
IF nCheat = 2 THEN
    FOR i := 0 TO pLink^.nThings - 1 DO
        DrawShape(SHAPE_THING, SHAPE_END, 1048576, pLink^.pThings[i].dwAngle, 112, pLink^.pThings[i].nX, pLink^.pThings[i].nY);
    END_FOR
END_IF
pScreen[320 * (MAP_HEIGHT + 1) / 2] := 96; // the middle
FOR i := 0 TO 9 DO
    IF arnMarkX[i] <> -1 THEN
        nX1 := ToPixels(arnMarkX[i] - nLeft);
        nY1 := MAP_HEIGHT - ToPixels(arnMarkY[i] - nBottom);
        IF (nX1 >= 0) AND (nX1 <= 315) AND (nY1 >= 0) AND (nY1 <= MAP_HEIGHT - 6) THEN
            n := pDraw^.Numbered('AMMNUM0', i);
            pDraw^.Patch(n, nX1, nY1);
        END_IF
    END_IF
END_FOR
''', None),
("method", "DrawGrid", '''METHOD PRIVATE DrawGrid
VAR
    n : DINT;
    nPart : DINT;
END_VAR
''', '''n := nLeft - INT_TO_DINT(pBlocks[0]) * 65536;
nPart := n MOD 8388608; // 128 map units
n := nLeft;
IF nPart <> 0 THEN
    n := n + 8388608 - nPart;
END_IF
WHILE n < nLeft + nWidth DO
    Line(n, nBottom, n, nBottom + nHeight, 104);
    n := n + 8388608;
END_WHILE
n := nBottom - INT_TO_DINT(pBlocks[1]) * 65536;
nPart := n MOD 8388608;
n := nBottom;
IF nPart <> 0 THEN
    n := n + 8388608 - nPart;
END_IF
WHILE n < nBottom + nHeight DO
    Line(nLeft, n, nLeft + nWidth, n, 104);
    n := n + 8388608;
END_WHILE
''', None),
("method", "DrawWalls", '''METHOD PRIVATE DrawWalls
VAR
    i : DINT;
    nInfo : DINT;
    nFlags : DINT;
    nColor : DINT; // 0 = do not draw
    nFront : DINT;
    nBack : DINT;
    nV1 : DINT;
    nV2 : DINT;
    pLine : POINTER TO ST_MapLine;
END_VAR
''', '''FOR i := 0 TO pLink^.nLines - 1 DO
    pLine := ADR(pLines[i]);
    nInfo := BYTE_TO_DINT(pLink^.pLineInfo[i]);
    nFlags := WORD_TO_DINT(pLine^.wFlags);
    nColor := 0;
    IF (nCheat > 0) OR (nInfo MOD 2 = 1) THEN
        IF (nFlags / 128 MOD 2 = 1) AND (nCheat = 0) THEN
            nColor := 0; // must not be on the map
        ELSIF pLine^.arSide[1] = 65535 THEN
            nColor := 176; // red: solid
        ELSIF nInfo >= 2 THEN
            nColor := 184; // teleporter
        ELSIF nFlags / 32 MOD 2 = 1 THEN
            nColor := 176; // secret door: looks solid
        ELSE
            nFront := pLink^.pSides[WORD_TO_DINT(pLine^.arSide[0])].nSector;
            nBack := pLink^.pSides[WORD_TO_DINT(pLine^.arSide[1])].nSector;
            IF pLink^.pSectors[nBack].nFloor <> pLink^.pSectors[nFront].nFloor THEN
                nColor := 64; // brown: a step
            ELSIF pLink^.pSectors[nBack].nCeiling <> pLink^.pSectors[nFront].nCeiling THEN
                nColor := 231; // yellow: a door
            ELSIF nCheat > 0 THEN
                nColor := 96;
            END_IF
        END_IF
    ELSIF (pLink^.nAllMap <> 0) AND (nFlags / 128 MOD 2 = 0) THEN
        nColor := 99; // from the computer map
    END_IF
    IF nColor > 0 THEN
        nV1 := WORD_TO_DINT(pLine^.wVertex1) * 2;
        nV2 := WORD_TO_DINT(pLine^.wVertex2) * 2;
        Line(INT_TO_DINT(pVertex[nV1]) * 65536, INT_TO_DINT(pVertex[nV1 + 1]) * 65536, INT_TO_DINT(pVertex[nV2]) * 65536, INT_TO_DINT(pVertex[nV2 + 1]) * 65536, nColor);
    END_IF
END_FOR
''', None),
("method", "DrawShape", '''// ---- a shape made of lines, turned to dwAngle
METHOD PRIVATE DrawShape
VAR_INPUT
    nFirst : DINT;
    nEnd : DINT;
    nSize : DINT;
    dwAngle : DWORD;
    nColor : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
VAR
    i : DINT;
    n : DINT;
    nSin : DINT;
    nCos : DINT;
    nA : DINT;
    nB : DINT;
    arnPoint : ARRAY[0..3] OF DINT;
END_VAR
''', '''n := DWORD_TO_DINT(SHR(dwAngle, 19));
nSin := pLink^.pSine[n];
nCos := pLink^.pSine[n + 2048];
FOR i := nFirst TO nEnd - 1 DO
    FOR n := 0 TO 1 DO
        nA := arnShape[i * 4 + n * 2];
        nB := arnShape[i * 4 + n * 2 + 1];
        IF nSize <> 65536 THEN
            nA := DoomMul(nSize, nA);
            nB := DoomMul(nSize, nB);
        END_IF
        IF dwAngle = 0 THEN
            arnPoint[n * 2] := nX + nA;
            arnPoint[n * 2 + 1] := nY + nB;
        ELSE
            arnPoint[n * 2] := nX + DoomMul(nA, nCos) - DoomMul(nB, nSin);
            arnPoint[n * 2 + 1] := nY + DoomMul(nA, nSin) + DoomMul(nB, nCos);
        END_IF
    END_FOR
    Line(arnPoint[0], arnPoint[1], arnPoint[2], arnPoint[3], nColor);
END_FOR
''', None),
("method", "Outside", '''// ---- on which sides is a pixel outside the map? 1 = left, 2 = right, 4 = below, 8 = above
METHOD PRIVATE Outside : DINT
VAR_INPUT
    nX : DINT;
    nY : DINT;
END_VAR
''', '''Outside := 0;
IF nY < 0 THEN
    Outside := 8;
ELSIF nY >= MAP_HEIGHT THEN
    Outside := 4;
END_IF
IF nX < 0 THEN
    Outside := Outside + 1;
ELSIF nX >= 320 THEN
    Outside := Outside + 2;
END_IF
''', "DINT"),
("method", "Line", '''// ---- draw a line, given in map units
METHOD PRIVATE Line
VAR_INPUT
    nMapX1 : DINT;
    nMapY1 : DINT;
    nMapX2 : DINT;
    nMapY2 : DINT;
    nColor : DINT;
END_VAR
VAR
    nRight : DINT;
    nTop : DINT;
    nOut1 : DINT;
    nOut2 : DINT;
    nOut : DINT;
    nDx : DINT;
    nDy : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
''', '''// Completely on one side of the map?
nRight := nLeft + nWidth;
nTop := nBottom + nHeight;
IF ((nMapY1 > nTop) AND (nMapY2 > nTop)) OR ((nMapY1 < nBottom) AND (nMapY2 < nBottom)) THEN
    RETURN;
END_IF
IF ((nMapX1 > nRight) AND (nMapX2 > nRight)) OR ((nMapX1 < nLeft) AND (nMapX2 < nLeft)) THEN
    RETURN;
END_IF
nX1 := ToPixels(nMapX1 - nLeft);
nY1 := MAP_HEIGHT - ToPixels(nMapY1 - nBottom);
nX2 := ToPixels(nMapX2 - nLeft);
nY2 := MAP_HEIGHT - ToPixels(nMapY2 - nBottom);
nOut1 := Outside(nX1, nY1);
nOut2 := Outside(nX2, nY2);

// Cut off what is outside, side by side
WHILE (nOut1 <> 0) OR (nOut2 <> 0) DO
    IF (nOut1 / 4 <> 0) AND (nOut1 / 4 = nOut2 / 4) THEN
        RETURN;
    END_IF
    IF (nOut1 MOD 4 <> 0) AND (nOut1 MOD 4 = nOut2 MOD 4) THEN
        RETURN;
    END_IF
    nOut := nOut1;
    IF nOut1 = 0 THEN
        nOut := nOut2;
    END_IF
    nDx := nX2 - nX1;
    nDy := nY2 - nY1;
    IF nOut >= 8 THEN
        nY := nDx * nY1;
        nX := nX1 + nY / (-nDy);
        nY := 0;
    ELSIF nOut >= 4 THEN
        nY := nDx * (nY1 - MAP_HEIGHT);
        nX := nX1 + nY / (-nDy);
        nY := MAP_HEIGHT - 1;
    ELSIF nOut >= 2 THEN
        nX := nDy * (319 - nX1);
        nY := nY1 + nX / nDx;
        nX := 319;
    ELSE
        nX := nDy * (-nX1);
        nY := nY1 + nX / nDx;
        nX := 0;
    END_IF
    IF nOut = nOut1 THEN
        nX1 := nX;
        nY1 := nY;
        nOut1 := Outside(nX, nY);
    ELSE
        nX2 := nX;
        nY2 := nY;
        nOut2 := Outside(nX, nY);
    END_IF
END_WHILE
Pixels(DINT_TO_BYTE(nColor));
''', None),
("method", "Pixels", '''// ---- draw the pixels from nX1, nY1 to nX2, nY2
METHOD PRIVATE Pixels
VAR_INPUT
    byColor : BYTE;
END_VAR
VAR
    nWide : DINT;
    nHigh : DINT;
    nStepX : DINT := 1;
    nStepY : DINT := 320;
    nError : DINT;
    nAt : DINT;
    i : DINT;
END_VAR
''', '''nWide := ABS(nX2 - nX1);
nHigh := ABS(nY2 - nY1);
IF nX2 < nX1 THEN
    nStepX := -1;
END_IF
IF nY2 < nY1 THEN
    nStepY := -320;
END_IF
nAt := nY1 * 320 + nX1;
IF nWide > nHigh THEN
    nError := 2 * nHigh - nWide;
    FOR i := 0 TO nWide DO
        pScreen[nAt] := byColor;
        IF nError >= 0 THEN
            nAt := nAt + nStepY;
            nError := nError - 2 * nWide;
        END_IF
        nAt := nAt + nStepX;
        nError := nError + 2 * nHigh;
    END_FOR
ELSE
    nError := 2 * nWide - nHigh;
    FOR i := 0 TO nHigh DO
        pScreen[nAt] := byColor;
        IF nError >= 0 THEN
            nAt := nAt + nStepX;
            nError := nError - 2 * nHigh;
        END_IF
        nAt := nAt + nStepY;
        nError := nError + 2 * nWide;
    END_FOR
END_IF
''', None),
("fb", "FB_DoomMemory", '''// Memory for the level: walls, rooms, monsters. A new level takes everything back.
// The block itself comes from FB_DoomWad, behind the WAD file
FUNCTION_BLOCK FB_DoomMemory
VAR
    pFree : POINTER TO BYTE;
    nLeft : DINT;
    // Thinkers that are gone, one waiting line per size. DOOM may look at
    // a dead monster a bit longer, so a place is used again as late as possible
    arpFirst : ARRAY[0..31] OF POINTER TO thinker_t;
    arpLast : ARRAY[0..31] OF POINTER TO thinker_t;
    arnWaiting : ARRAY[0..31] OF DINT;
END_VAR
''', '''
''', None),
("method", "Z_Clear", '''// ---- a new level: all memory is free
METHOD Z_Clear
VAR
    i : DINT;
END_VAR
''', '''pFree := GVL_Doom.pMemory;
nLeft := GVL_Doom.nMemorySize;
FOR i := 0 TO 31 DO
    arpFirst[i] := 0;
    arpLast[i] := 0;
    arnWaiting[i] := 0;
END_FOR
''', None),
("method", "Take", '''// ---- the next nSize bytes, all 0. The result is in GVL_Doom.pTaken
METHOD Take
VAR_INPUT
    nSize : DINT;
END_VAR
VAR
    pClear : POINTER TO LWORD;
    n : DINT;
END_VAR
''', '''nSize := (nSize + 15) / 16 * 16;
IF nSize > nLeft THEN
    GVL_Doom.sError := 'This level is too big for the memory';
    pFree := GVL_Doom.pMemory; // the game stops, but it must not write somewhere else
    nLeft := GVL_Doom.nMemorySize;
    nSize := MIN(nSize, nLeft);
END_IF
pClear := ADR(pFree^);
FOR n := 0 TO nSize / 8 - 1 DO
    pClear[n] := 0;
END_FOR
GVL_Doom.pTaken := pFree;
pFree := ADR(pFree[nSize]);
nLeft := nLeft - nSize;
''', None),
("method", "TakeThinker", '''// ---- memory for a monster, a moving door and so on
METHOD TakeThinker
VAR_INPUT
    nSize : DINT;
END_VAR
VAR
    pOld : POINTER TO thinker_t;
    pClear : POINTER TO DWORD;
    n : DINT;
END_VAR
''', '''n := MIN(nSize / 16, 31);
IF arnWaiting[n] > 64 THEN
    pOld := arpFirst[n];
    arpFirst[n] := pOld^.pWaiting;
    arnWaiting[n] := arnWaiting[n] - 1;
    pClear := ADR(pOld^);
    GVL_Doom.pTaken := ADR(pOld^);
    FOR n := 0 TO nSize / 4 - 1 DO
        pClear[n] := 0;
    END_FOR
ELSE
    Take(nSize);
    pOld := ADR(GVL_Doom.pTaken^);
END_IF
pOld^.nSize := nSize;
''', None),
("method", "Z_FreeThinker", '''// ---- this one is gone
METHOD Z_FreeThinker
VAR_INPUT
    thinker : POINTER TO thinker_t;
END_VAR
VAR
    n : DINT;
END_VAR
''', '''n := MIN(thinker^.nSize / 16, 31);
thinker^.pWaiting := 0;
IF arnWaiting[n] = 0 THEN
    arpFirst[n] := thinker;
ELSE
    arpLast[n]^.pWaiting := thinker;
END_IF
arpLast[n] := thinker;
arnWaiting[n] := arnWaiting[n] + 1;
''', None),
("fb", "FB_DoomMenu", '''// The menus, the questions and the function keys.
// Translated from id Software's m_menu.c (GPL version 2).
FUNCTION_BLOCK FB_DoomMenu
VAR CONSTANT
    MENU_MAIN : DINT := 0;
    MENU_EPISODE : DINT := 1;
    MENU_SKILL : DINT := 2;
    MENU_OPTIONS : DINT := 3;
    MENU_READ1 : DINT := 4;
    MENU_READ2 : DINT := 5;
    MENU_SOUND : DINT := 6;
    MENU_LOAD : DINT := 7;
    MENU_SAVE : DINT := 8;
    ASK_NOTHING : DINT := 0; // what a question is about
    ASK_QUIT : DINT := 1;
    ASK_END : DINT := 2;
    ASK_NIGHTMARE : DINT := 3;
    ASK_QUICKSAVE : DINT := 4;
    ASK_QUICKLOAD : DINT := 5;
END_VAR
VAR
    pLink : POINTER TO ST_DoomLink;
    pDraw : POINTER TO FB_DoomDraw;
    xSized : BOOL; // the size of the view was set
    xMessages : BOOL; // messages were switched on or off
    // ---- the menus, 8 places for each
    arnCount : ARRAY[0..8] OF DINT := [6, 4, 5, 8, 1, 1, 4, 6, 6];
    arnBack : ARRAY[0..8] OF DINT := [-1, 0, 1, 0, 0, 4, 3, 0, 0];
    arnX : ARRAY[0..8] OF DINT := [97, 48, 48, 60, 280, 330, 80, 80, 80];
    arnY : ARRAY[0..8] OF DINT := [64, 63, 63, 37, 185, 175, 64, 54, 54];
    arnLast : ARRAY[0..8] OF DINT := [0, 0, 2, 0, 0, 0, 0, 0, 0]; // chosen the last time
    arsLetters : ARRAY[0..8] OF STRING(8) := ['nolsrq', 'ktit', 'ihhun', 'emgs m s', '', '', 's m ', '123456', '123456'];
    arsItem : ARRAY[0..71] OF STRING(8) := [
        'M_NGAME', 'M_OPTION', 'M_LOADG', 'M_SAVEG', 'M_RDTHIS', 'M_QUITG', '', '',
        'M_EPI1', 'M_EPI2', 'M_EPI3', 'M_EPI4', '', '', '', '',
        'M_JKILL', 'M_ROUGH', 'M_HURT', 'M_ULTRA', 'M_NMARE', '', '', '',
        'M_ENDGAM', 'M_MESSG', 'M_DETAIL', 'M_SCRNSZ', '', 'M_MSENS', '', 'M_SVOL',
        '', '', '', '', '', '', '', '',
        '', '', '', '', '', '', '', '',
        'M_SFXVOL', '', 'M_MUSVOL', '', '', '', '', '',
        '', '', '', '', '', '', '', '',
        '', '', '', '', '', '', '', ''];
    // ---- now
    nMenu : DINT;
    nItem : DINT;
    nMenuTics : DINT;
    nSkull : DINT;
    nSkullTime : DINT := 10;
    nEpisode : DINT;
    // ---- question
    xAsking : BOOL;
    xNeedsAnswer : BOOL; // only y, n, space and Esc
    nAbout : DINT;
    arText : ARRAY[0..255] OF BYTE;
    nText : DINT;
    arRow : ARRAY[0..80] OF BYTE;
    // ---- saved games
    arNames : ARRAY[0..143] OF BYTE; // 6 x 24
    arxUsed : ARRAY[0..5] OF BOOL;
    xTyping : BOOL;
    nPlace : DINT;
    nLength : DINT;
    arOldName : ARRAY[0..23] OF BYTE;
    nQuickPlace : DINT := -1; // -1 = none yet, -2 = the next one
    arnQuitSound : ARRAY[0..15] OF DINT := [57, 26, 27, 31, 35, 36, 38, 52, 80, 93, 95, 31, 56, 72, 78, 52]; // DOOM, then DOOM 2
    arsQuit : ARRAY[0..15] OF STRING(80) := [
        'are you sure you want to$Lquit this great game?',
        'please don$'t leave, there$'s more$Ldemons to toast!',
        'let$'s beat it -- this is turning$Linto a bloodbath!',
        'i wouldn$'t leave if i were you.$Ldos is much worse.',
        'you$'re trying to say you like dos$Lbetter than me, right?',
        'don$'t leave yet -- there$'s a$Ldemon around that corner!',
        'ya know, next time you come in here$Li$'m gonna toast ya.',
        'go ahead and leave. see if i care.',
        'are you sure you want to$Lquit this great game?',
        'you want to quit?$Lthen, thou hast lost an eighth!',
        'don$'t go now, there$'s a $Ldimensional shambler waiting$Lat the dos prompt!',
        'get outta here and go back$Lto your boring programs.',
        'if i were your boss, i$'d $L deathmatch ya in a minute!',
        'look, bud. you leave now$Land you forfeit your body count!',
        'just leave. when you come$Lback, i$'ll be waiting with a bat.',
        'you$'re lucky i don$'t smack$Lyou for thinking about leaving.'];
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once: the menus are a little different in every version of DOOM
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
    pDrawer : POINTER TO FB_DoomDraw;
END_VAR
''', '''pLink := pShared;
pDraw := pDrawer;
IF pLink^.nMode = 2 THEN
    arnCount[MENU_MAIN] := 5; // no "Read This"
    arsItem[4] := 'M_QUITG';
    arsLetters[MENU_MAIN] := 'nolsq';
    arnY[MENU_MAIN] := 72;
    arnBack[MENU_SKILL] := MENU_MAIN;
    arnY[MENU_READ1] := 165;
    arnX[MENU_READ1] := 330;
END_IF
IF pLink^.nVersion < 6 THEN
    arnCount[MENU_EPISODE] := 3;
ELSE
    arnX[MENU_READ1] := 330;
    arnY[MENU_READ1] := 175;
END_IF
''', None),
("method", "WasSized", '''// ---- was the size of the view set since the last question?
METHOD WasSized : BOOL
''', '''WasSized := xSized;
xSized := FALSE;
''', "BOOL"),
("method", "WasMessages", '''// ---- were messages switched on or off since the last question?
METHOD WasMessages : BOOL
''', '''WasMessages := xMessages;
xMessages := FALSE;
''', "BOOL"),
("method", "AddText", '''// ---- add to the text of a question
METHOD PRIVATE AddText
VAR_INPUT
    sText : STRING(80);
END_VAR
''', '''AddBytes(ADR(sText));
''', None),
("method", "AddBytes", '''METHOD PRIVATE AddBytes
VAR_INPUT
    pText : POINTER TO BYTE;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''WHILE (pText[i] <> 0) AND (nText < 255) DO
    arText[nText] := pText[i];
    nText := nText + 1;
    i := i + 1;
END_WHILE
arText[nText] := 0;
''', None),
("method", "Ask", '''// ---- show the text and wait for a key
METHOD PRIVATE Ask
VAR_INPUT
    nQuestion : DINT;
END_VAR
''', '''nAbout := nQuestion;
xNeedsAnswer := nQuestion <> ASK_NOTHING;
xAsking := TRUE;
nText := 0; // the next text starts from the beginning
pLink^.nMenuActive := 1;
''', None),
("method", "Go", '''// ---- open a menu
METHOD PRIVATE Go
VAR_INPUT
    nNew : DINT;
END_VAR
''', '''nMenu := nNew;
nItem := arnLast[nNew];
''', None),
("method", "Open", '''METHOD Open
''', '''IF pLink^.nMenuActive = 0 THEN
    pLink^.nMenuActive := 1;
    Go(MENU_MAIN);
END_IF
''', None),
("method", "ReadNames", '''// ---- the names of the saved games
METHOD PRIVATE ReadNames
VAR
    i : DINT;
    j : DINT;
    sEmpty : STRING(23) := 'empty slot';
END_VAR
''', '''FOR i := 0 TO 5 DO
    arxUsed[i] := pLink^.arnSaveUsed[i] <> 0;
    FOR j := 0 TO 23 DO
        IF arxUsed[i] THEN
            arNames[i * 24 + j] := pLink^.arSaveNames[i * 24 + j];
        ELSE
            arNames[i * 24 + j] := sEmpty[j];
        END_IF
    END_FOR
END_FOR
''', None),
("method", "Save", '''METHOD PRIVATE Save
VAR_INPUT
    nWhere : DINT;
END_VAR
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 23 DO
    pLink^.arSaveNames[nWhere * 24 + j] := arNames[nWhere * 24 + j];
END_FOR
pLink^.nCommand := 3;
pLink^.nArg1 := nWhere;
pLink^.nMenuActive := 0;
IF nQuickPlace = -2 THEN
    nQuickPlace := nWhere;
END_IF
''', None),
("method", "Load", '''METHOD PRIVATE Load
VAR_INPUT
    nWhere : DINT;
END_VAR
''', '''pLink^.nCommand := 2;
pLink^.nArg1 := nWhere;
pLink^.nMenuActive := 0;
''', None),
("method", "OpenSave", '''METHOD PRIVATE OpenSave
''', '''IF pLink^.nUserGame = 0 THEN
    AddText('you can$'t save if you aren$'t playing!$L$Lpress a key.');
    Ask(ASK_NOTHING);
ELSIF pLink^.nGameState = 0 THEN
    Go(MENU_SAVE);
    ReadNames();
END_IF
''', None),
("method", "NewGame", '''METHOD PRIVATE NewGame
VAR_INPUT
    nSkill : DINT;
END_VAR
''', '''pLink^.nCommand := 1;
pLink^.nArg1 := nSkill;
pLink^.nArg2 := nEpisode + 1;
pLink^.nMenuActive := 0;
''', None),
("method", "EndGame", '''METHOD PRIVATE EndGame
''', '''IF pLink^.nUserGame <> 0 THEN
    AddText('are you sure you want to end the game?$L$Lpress y or n.');
    Ask(ASK_END);
ELSE
    GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
END_IF
''', None),
("method", "QuitGame", '''METHOD PRIVATE QuitGame
VAR
    n : DINT;
END_VAR
''', '''n := pLink^.nGameTic MOD 8;
IF pLink^.nMission <> 0 THEN
    n := n + 8;
END_IF
AddText(arsQuit[n]);
AddText('$L$L(press y to quit to dos.)');
Ask(ASK_QUIT);
''', None),
("method", "SwitchMessages", '''METHOD PRIVATE SwitchMessages
VAR
    n : DINT;
END_VAR
''', '''pLink^.nMessages := 1 - pLink^.nMessages;
IF pLink^.nMessages = 0 THEN
    n := DoomSay(pLink, 'Messages OFF');
ELSE
    n := DoomSay(pLink, 'Messages ON');
END_IF
xMessages := TRUE;
''', None),
("method", "SwitchDetail", '''METHOD PRIVATE SwitchDetail
VAR
    n : DINT;
END_VAR
''', '''pLink^.nDetail := 1 - pLink^.nDetail;
xSized := TRUE;
IF pLink^.nDetail = 0 THEN
    n := DoomSay(pLink, 'High detail');
ELSE
    n := DoomSay(pLink, 'Low detail');
END_IF
''', None),
("method", "ChangeSize", '''METHOD PRIVATE ChangeSize
VAR_INPUT
    nStep : DINT; // -1 or 1
END_VAR
''', '''pLink^.nBlocks := LIMIT(3, pLink^.nBlocks + nStep, 11);
xSized := TRUE;
''', None),
("method", "Choose", '''// ---- the player chose something
METHOD PRIVATE Choose
''', '''CASE nMenu OF
    0: // main menu
        IF (nItem = 0) AND (pLink^.nMode = 2) THEN
            Go(MENU_SKILL);
        ELSIF nItem = 0 THEN
            Go(MENU_EPISODE);
        ELSIF nItem = 1 THEN
            Go(MENU_OPTIONS);
        ELSIF nItem = 2 THEN
            Go(MENU_LOAD);
            ReadNames();
        ELSIF nItem = 3 THEN
            OpenSave();
        ELSIF nItem = arnCount[MENU_MAIN] - 1 THEN
            QuitGame();
        ELSE
            Go(MENU_READ1);
        END_IF
    1: // episode
        IF (pLink^.nMode = 0) AND (nItem > 0) THEN
            AddText('this is the shareware version of doom.$L$L');
            AddText('you need to order the entire trilogy.$L$Lpress a key.');
            Ask(ASK_NOTHING);
            Go(MENU_READ1);
        ELSE
            nEpisode := nItem;
            Go(MENU_SKILL);
        END_IF
    2: // skill
        IF nItem = 4 THEN
            AddText('are you sure? this skill level$Lisn$'t even remotely fair.$L$Lpress y or n.');
            Ask(ASK_NIGHTMARE);
        ELSE
            NewGame(nItem);
        END_IF
    3: // options
        IF nItem = 0 THEN
            EndGame();
        ELSIF nItem = 1 THEN
            SwitchMessages();
        ELSIF nItem = 2 THEN
            SwitchDetail();
        ELSIF nItem = 7 THEN
            Go(MENU_SOUND);
        ELSE
            Slide(1);
        END_IF
    4: // first page of Read This
        IF (pLink^.nVersion < 5) AND (pLink^.nMode <> 2) THEN
            Go(MENU_READ2);
        ELSE
            Go(MENU_MAIN);
        END_IF
    5: // second page
        Go(MENU_MAIN);
    6: // sound
        Slide(1);
    7: // load
        IF arxUsed[nItem] THEN
            Load(nItem);
        END_IF
    8: // save: type a name first
        TypeName();
END_CASE
''', None),
("method", "TypeName", '''METHOD PRIVATE TypeName
VAR
    j : DINT;
END_VAR
''', '''xTyping := TRUE;
nPlace := nItem;
FOR j := 0 TO 23 DO
    arOldName[j] := arNames[nPlace * 24 + j];
END_FOR
IF NOT arxUsed[nPlace] THEN
    arNames[nPlace * 24] := 0;
END_IF
nLength := 0;
WHILE arNames[nPlace * 24 + nLength] <> 0 DO
    nLength := nLength + 1;
END_WHILE
''', None),
("method", "IsSlider", '''// ---- does this line have a slider?
METHOD PRIVATE IsSlider : BOOL
''', '''IF nMenu = MENU_OPTIONS THEN
    IsSlider := (nItem = 3) OR (nItem = 5);
ELSE
    IsSlider := nMenu = MENU_SOUND;
END_IF
''', "BOOL"),
("method", "IsEmpty", '''METHOD PRIVATE IsEmpty : BOOL
''', '''IF nMenu = MENU_OPTIONS THEN
    IsEmpty := (nItem = 4) OR (nItem = 6);
ELSE
    IsEmpty := (nMenu = MENU_SOUND) AND (nItem MOD 2 = 1);
END_IF
''', "BOOL"),
("method", "Slide", '''// ---- move the slider of this line
METHOD PRIVATE Slide
VAR_INPUT
    nStep : DINT; // -1 or 1
END_VAR
''', '''IF nMenu = MENU_SOUND THEN
    IF nItem = 0 THEN
        pLink^.nSfxVolume := LIMIT(0, pLink^.nSfxVolume + nStep, 15);
    ELSE
        pLink^.nMusicVolume := LIMIT(0, pLink^.nMusicVolume + nStep, 15);
    END_IF
ELSIF nItem = 3 THEN
    ChangeSize(nStep);
ELSE
    pLink^.nMouse := LIMIT(0, pLink^.nMouse + nStep, 9);
END_IF
''', None),
("method", "Key", '''// ---- a key went down. TRUE = the menu used it
METHOD Key : BOOL
VAR_INPUT
    nKey : DINT;
    nTyped : DINT;
END_VAR
VAR
    n : DINT;
    i : DINT;
    sound : DINT;
    pLetters : POINTER TO BYTE;
END_VAR
''', '''Key := TRUE;
IF xTyping THEN
    TypeKey(nKey, nTyped);
    RETURN;
END_IF
IF xAsking THEN
    IF xNeedsAnswer AND (nKey <> 32) AND (nKey <> 27) AND (nKey <> 121) AND (nKey <> 110) THEN
        Key := FALSE;
        RETURN;
    END_IF
    xAsking := FALSE;
    GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHX);
    IF nKey = 121 THEN
        Answer();
    END_IF
    pLink^.nMenuActive := 0;
    RETURN;
END_IF
IF pLink^.nMenuActive = 0 THEN
    Key := QuickKey(nKey);
    RETURN;
END_IF

CASE nKey OF
    175: // down
        nItem := (nItem + 1) MOD arnCount[nMenu];
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PSTOP);
        WHILE IsEmpty() DO
            nItem := (nItem + 1) MOD arnCount[nMenu];
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PSTOP);
        END_WHILE
    173: // up
        nItem := (nItem + arnCount[nMenu] - 1) MOD arnCount[nMenu];
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PSTOP);
        WHILE IsEmpty() DO
            nItem := (nItem + arnCount[nMenu] - 1) MOD arnCount[nMenu];
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PSTOP);
        END_WHILE
    172: // left
        IF IsSlider() THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_STNMOV);
            Slide(-1);
        END_IF
    174: // right
        IF IsSlider() THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_STNMOV);
            Slide(1);
        END_IF
    13: // Enter
        arnLast[nMenu] := nItem;
        IF IsSlider() THEN
            sound := GVL_DoomC.SFX_STNMOV;
        ELSIF (nMenu = MENU_LOAD) AND_THEN NOT arxUsed[nItem] THEN
            sound := 0; // nothing to load
        ELSE
            sound := GVL_DoomC.SFX_PISTOL;
        END_IF
        Choose();
        IF sound <> 0 THEN
            GVL_Doom.fbSounds.S_StartSound(0, sound);
        END_IF
    27: // Esc
        arnLast[nMenu] := nItem;
        pLink^.nMenuActive := 0;
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHX);
    127: // Backspace
        arnLast[nMenu] := nItem;
        IF arnBack[nMenu] >= 0 THEN
            Go(arnBack[nMenu]);
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        END_IF
ELSE
    // The first letter of a line, the next one first
    Key := FALSE;
    IF (nTyped > 32) AND (nTyped < 127) AND (nMenu <> MENU_READ1) AND (nMenu <> MENU_READ2) THEN
        pLetters := ADR(arsLetters[nMenu]);
        FOR i := 1 TO arnCount[nMenu] DO
            n := (nItem + i) MOD arnCount[nMenu];
            IF BYTE_TO_DINT(pLetters[n]) = nTyped THEN
                nItem := n;
                GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PSTOP);
                Key := TRUE;
                EXIT;
            END_IF
        END_FOR
    END_IF
END_CASE
''', "BOOL"),
("method", "Answer", '''// ---- the answer to a question was yes
METHOD PRIVATE Answer
VAR
    n : DINT;
END_VAR
''', '''CASE nAbout OF
    1:
        n := pLink^.nGameTic / 4 MOD 8;
        IF pLink^.nMode = 2 THEN
            n := n + 8;
        END_IF
        GVL_Doom.fbSounds.S_StartSound(0, arnQuitSound[n]);
        pLink^.nCommand := 5;
    2:
        arnLast[nMenu] := nItem;
        pLink^.nCommand := 4;
    3:
        NewGame(4);
    4:
        Save(nQuickPlace);
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHX);
    5:
        Load(nQuickPlace);
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHX);
END_CASE
''', None),
("method", "TypeKey", '''// ---- typing the name of a saved game
METHOD PRIVATE TypeKey
VAR_INPUT
    nKey : DINT;
    nTyped : DINT;
END_VAR
VAR
    j : DINT;
END_VAR
''', '''IF nKey = 127 THEN
    IF nLength > 0 THEN
        nLength := nLength - 1;
        arNames[nPlace * 24 + nLength] := 0;
    END_IF
ELSIF nKey = 27 THEN
    xTyping := FALSE;
    FOR j := 0 TO 23 DO
        arNames[nPlace * 24 + j] := arOldName[j];
    END_FOR
ELSIF nKey = 13 THEN
    xTyping := FALSE;
    IF nLength > 0 THEN
        Save(nPlace);
    END_IF
ELSE
    IF (nTyped >= 97) AND (nTyped <= 122) THEN
        nTyped := nTyped - 32;
    END_IF
    IF (nTyped >= 32) AND (nTyped <= 95) AND (nLength < 23) THEN
        IF pDraw^.Width(ADR(arNames[nPlace * 24])) < 176 THEN
            arNames[nPlace * 24 + nLength] := DINT_TO_BYTE(nTyped);
            nLength := nLength + 1;
            arNames[nPlace * 24 + nLength] := 0;
        END_IF
    END_IF
END_IF
''', None),
("method", "QuickKey", '''// ---- keys that work without a menu
METHOD PRIVATE QuickKey : BOOL
VAR_INPUT
    nKey : DINT;
END_VAR
VAR
    n : DINT;
    sGamma : STRING(30);
END_VAR
''', '''QuickKey := TRUE;
CASE nKey OF
    45: // -
        QuickKey := pLink^.nMapActive = 0;
        IF QuickKey THEN
            ChangeSize(-1);
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_STNMOV);
        END_IF
    61: // =
        QuickKey := pLink^.nMapActive = 0;
        IF QuickKey THEN
            ChangeSize(1);
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_STNMOV);
        END_IF
    27: // Esc
        Open();
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
    187: // F1
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        Open();
        nMenu := MENU_READ1;
        IF pLink^.nMode = 3 THEN
            nMenu := MENU_READ2;
        END_IF
        nItem := 0;
    188: // F2
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        Open();
        OpenSave();
    189: // F3
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        Open();
        Go(MENU_LOAD);
        ReadNames();
    190: // F4
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        Open();
        nMenu := MENU_SOUND;
        nItem := 0;
    191: // F5
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        SwitchDetail();
    192: // F6
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        QuickSave();
    193: // F7
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        EndGame();
    194: // F8
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        SwitchMessages();
    195: // F9
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        IF nQuickPlace < 0 THEN
            AddText('you haven$'t picked a quicksave slot yet!$L$Lpress a key.');
            Ask(ASK_NOTHING);
        ELSE
            AddText('do you want to quickload the game named$L$L$'');
            AddBytes(ADR(arNames[nQuickPlace * 24]));
            AddText('$'?$L$Lpress y or n.');
            Ask(ASK_QUICKLOAD);
        END_IF
    196: // F10
        GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SWTCHN);
        QuitGame();
    215: // F11
        pLink^.nGamma := (pLink^.nGamma + 1) MOD 5;
        IF pLink^.nGamma = 0 THEN
            n := DoomSay(pLink, 'Gamma correction OFF');
        ELSE
            sGamma := 'Gamma correction level 1';
            sGamma[23] := DINT_TO_BYTE(48 + pLink^.nGamma);
            n := DoomSay(pLink, sGamma);
        END_IF
ELSE
    QuickKey := FALSE;
END_CASE
''', "BOOL"),
("method", "QuickSave", '''METHOD PRIVATE QuickSave
''', '''IF pLink^.nUserGame = 0 THEN
    GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_OOF);
    RETURN;
END_IF
IF pLink^.nGameState <> 0 THEN
    RETURN;
END_IF
IF nQuickPlace < 0 THEN
    Open();
    ReadNames();
    Go(MENU_SAVE);
    nQuickPlace := -2; // this will be the one
ELSE
    AddText('quicksave over your game named$L$L$'');
    AddBytes(ADR(arNames[nQuickPlace * 24]));
    AddText('$'?$L$Lpress y or n.');
    Ask(ASK_QUICKSAVE);
END_IF
''', None),
("method", "DrawSlider", '''// ---- a slider
METHOD PRIVATE DrawSlider
VAR_INPUT
    nLine : DINT;
    nWidth : DINT;
    nValue : DINT;
END_VAR
VAR
    i : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
''', '''nX := arnX[nMenu];
nY := arnY[nMenu] + nLine * 16;
pDraw^.Patch(pDraw^.Lump('M_THERML'), nX, nY);
FOR i := 1 TO nWidth DO
    pDraw^.Patch(pDraw^.Lump('M_THERMM'), nX + i * 8, nY);
END_FOR
pDraw^.Patch(pDraw^.Lump('M_THERMR'), nX + 8 + nWidth * 8, nY);
pDraw^.Patch(pDraw^.Lump('M_THERMO'), nX + 8 + nValue * 8, nY);
''', None),
("method", "DrawNames", '''// ---- the list of saved games
METHOD PRIVATE DrawNames
VAR
    i : DINT;
    j : DINT;
    nY : DINT;
END_VAR
''', '''FOR i := 0 TO 5 DO
    nY := 54 + i * 16;
    pDraw^.Patch(pDraw^.Lump('M_LSLEFT'), 72, nY + 7);
    FOR j := 0 TO 23 DO
        pDraw^.Patch(pDraw^.Lump('M_LSCNTR'), 80 + j * 8, nY + 7);
    END_FOR
    pDraw^.Patch(pDraw^.Lump('M_LSRGHT'), 272, nY + 7);
    pDraw^.Text(ADR(arNames[i * 24]), 80, nY, 12, 24);
    IF xTyping AND (i = nPlace) THEN
        pDraw^.Patch(pDraw^.Lump('STCFN095'), 80 + pDraw^.Width(ADR(arNames[i * 24])), nY);
    END_IF
END_FOR
''', None),
("method", "DrawQuestion", '''// ---- a question, every line in the middle
METHOD PRIVATE DrawQuestion
VAR
    i : DINT;
    n : DINT;
    nY : DINT;
    nHeight : DINT;
END_VAR
''', '''nHeight := pDraw^.LineHeight();
n := nHeight;
WHILE arText[i] <> 0 DO
    IF arText[i] = 10 THEN
        n := n + nHeight;
    END_IF
    i := i + 1;
END_WHILE
nY := 100 - n / 2;
i := 0;
WHILE arText[i] <> 0 DO
    n := 0;
    WHILE (arText[i] <> 0) AND (arText[i] <> 10) DO
        IF n < 80 THEN
            arRow[n] := arText[i];
            n := n + 1;
        END_IF
        i := i + 1;
    END_WHILE
    arRow[n] := 0;
    pDraw^.Text(ADR(arRow), 160 - pDraw^.Width(ADR(arRow)) / 2, nY, 0, 80);
    nY := nY + nHeight;
    IF arText[i] = 10 THEN
        i := i + 1;
    END_IF
END_WHILE
''', None),
("method", "Draw", '''// ---- draw what is open
METHOD Draw
VAR
    i : DINT;
END_VAR
''', '''WHILE nMenuTics <> pLink^.nMenuTics DO
    IF (pLink^.nMenuTics < nMenuTics) OR (pLink^.nMenuTics > nMenuTics + 1000) THEN
        nMenuTics := pLink^.nMenuTics - 1; // after a download
    END_IF
    nMenuTics := nMenuTics + 1;
    nSkullTime := nSkullTime - 1;
    IF nSkullTime <= 0 THEN
        nSkullTime := 8;
        nSkull := 1 - nSkull;
    END_IF
END_WHILE
IF xAsking THEN
    DrawQuestion();
    RETURN;
END_IF
IF pLink^.nMenuActive = 0 THEN
    RETURN;
END_IF

CASE nMenu OF
    0:
        pDraw^.Patch(pDraw^.Lump('M_DOOM'), 94, 2);
    1:
        pDraw^.Patch(pDraw^.Lump('M_EPISOD'), 54, 38);
    2:
        pDraw^.Patch(pDraw^.Lump('M_NEWG'), 96, 14);
        pDraw^.Patch(pDraw^.Lump('M_SKILL'), 54, 38);
    3:
        pDraw^.Patch(pDraw^.Lump('M_OPTTTL'), 108, 15);
        IF pLink^.nDetail = 0 THEN
            pDraw^.Patch(pDraw^.Lump('M_GDHIGH'), 235, 69);
        ELSE
            pDraw^.Patch(pDraw^.Lump('M_GDLOW'), 235, 69);
        END_IF
        IF pLink^.nMessages = 0 THEN
            pDraw^.Patch(pDraw^.Lump('M_MSGOFF'), 180, 53);
        ELSE
            pDraw^.Patch(pDraw^.Lump('M_MSGON'), 180, 53);
        END_IF
        DrawSlider(6, 10, pLink^.nMouse);
        DrawSlider(4, 9, pLink^.nBlocks - 3);
    4:
        IF pLink^.nVersion = 6 THEN
            pDraw^.Patch(pDraw^.Lump('HELP1'), 0, 0);
        ELSIF (pLink^.nMode = 2) OR (pLink^.nVersion > 6) THEN
            pDraw^.Patch(pDraw^.Lump('HELP'), 0, 0);
        ELSE
            pDraw^.Patch(pDraw^.Lump('HELP2'), 0, 0);
        END_IF
    5:
        pDraw^.Patch(pDraw^.Lump('HELP1'), 0, 0);
    6:
        pDraw^.Patch(pDraw^.Lump('M_SVOL'), 60, 38);
        DrawSlider(1, 16, pLink^.nSfxVolume);
        DrawSlider(3, 16, pLink^.nMusicVolume);
    7:
        pDraw^.Patch(pDraw^.Lump('M_LOADG'), 72, 28);
        DrawNames();
    8:
        pDraw^.Patch(pDraw^.Lump('M_SAVEG'), 72, 28);
        DrawNames();
END_CASE
FOR i := 0 TO arnCount[nMenu] - 1 DO
    pDraw^.Patch(pDraw^.Lump(arsItem[nMenu * 8 + i]), arnX[nMenu], arnY[nMenu] + i * 16);
END_FOR
IF nSkull = 0 THEN
    pDraw^.Patch(pDraw^.Lump('M_SKULL1'), arnX[nMenu] - 32, arnY[nMenu] - 5 + nItem * 16);
ELSE
    pDraw^.Patch(pDraw^.Lump('M_SKULL2'), arnX[nMenu] - 32, arnY[nMenu] - 5 + nItem * 16);
END_IF
''', None),
("fb", "FB_DoomMoves", '''// Moving, sliding along walls, shooting and using.
// Translated from id Software's p_map.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomMoves
''', '''
''', None),
("method", "PIT_StompThing", '''// TELEPORT MOVE
METHOD PIT_StompThing : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    blockdist : DINT;
END_VAR
''', '''IF (thing^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    PIT_StompThing := TRUE;
    RETURN;
END_IF
blockdist := thing^.radius + GVL_Doom.tmthing^.radius;
IF ABS(thing^.x - GVL_Doom.tmx) >= blockdist OR_ELSE ABS(thing^.y - GVL_Doom.tmy) >= blockdist THEN
    // didn't hit it
    PIT_StompThing := TRUE;
    RETURN;
END_IF
// don't clip against self
IF thing = GVL_Doom.tmthing THEN
    PIT_StompThing := TRUE;
    RETURN;
END_IF
// monsters don't stomp things except on boss level
IF GVL_Doom.tmthing^.player = 0 AND_THEN GVL_Doom.gamemap <> 30 THEN
    PIT_StompThing := FALSE;
    RETURN;
END_IF
GVL_Doom.fbDamage.P_DamageMobj(thing, GVL_Doom.tmthing, GVL_Doom.tmthing, 10000);
PIT_StompThing := TRUE;
''', "BOOL"),
("method", "P_TeleportMove", '''METHOD P_TeleportMove : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
    x : DINT;
    y : DINT;
END_VAR
VAR
    xl : DINT;
    xh : DINT;
    yl : DINT;
    yh : DINT;
    bx : DINT;
    by1 : DINT;
    newsubsec : POINTER TO subsector_t;
END_VAR
''', '''// kill anything occupying the position
GVL_Doom.tmthing := thing;
GVL_Doom.tmflags := thing^.flags;
GVL_Doom.tmx := x;
GVL_Doom.tmy := y;
GVL_Doom.arTmbbox[GVL_DoomC.BOXTOP] := y + GVL_Doom.tmthing^.radius;
GVL_Doom.arTmbbox[GVL_DoomC.BOXBOTTOM] := y - GVL_Doom.tmthing^.radius;
GVL_Doom.arTmbbox[GVL_DoomC.BOXRIGHT] := x + GVL_Doom.tmthing^.radius;
GVL_Doom.arTmbbox[GVL_DoomC.BOXLEFT] := x - GVL_Doom.tmthing^.radius;
newsubsec := GVL_Doom.fbGeometry.R_PointInSubsector(x, y);
GVL_Doom.ceilingline := 0;
// The base floor/ceiling is from the subsector
// that contains the point.
// Any contacted lines the step closer together
// will adjust them.
GVL_Doom.tmdropoffz := newsubsec^.sector^.floorheight;
GVL_Doom.tmfloorz := GVL_Doom.tmdropoffz;
GVL_Doom.tmceilingz := newsubsec^.sector^.ceilingheight;
GVL_Doom.validcount := GVL_Doom.validcount + 1;
GVL_Doom.numspechit := 0;
// stomp on any things contacted
xl := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXLEFT] - GVL_Doom.bmaporgx - GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
xh := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXRIGHT] - GVL_Doom.bmaporgx + GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
yl := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXBOTTOM] - GVL_Doom.bmaporgy - GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
yh := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXTOP] - GVL_Doom.bmaporgy + GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
bx := xl;
WHILE bx <= xh DO
    by1 := yl;
    WHILE by1 <= yh DO
        IF NOT GVL_Doom.fbGeometry.P_BlockThingsIterator(bx, by1, GVL_DoomC.F_PIT_STOMP_THING) THEN
            P_TeleportMove := FALSE;
            RETURN;
        END_IF
        by1 := by1 + 1;
    END_WHILE
    bx := bx + 1;
END_WHILE
// the move is ok,
// so link the thing into its new position
GVL_Doom.fbGeometry.P_UnsetThingPosition(thing);
thing^.floorz := GVL_Doom.tmfloorz;
thing^.ceilingz := GVL_Doom.tmceilingz;
thing^.x := x;
thing^.y := y;
GVL_Doom.fbGeometry.P_SetThingPosition(thing);
P_TeleportMove := TRUE;
''', "BOOL"),
("method", "PIT_CheckLine", '''// Adjusts tmfloorz and tmceilingz as lines are contacted
METHOD PIT_CheckLine : BOOL
VAR_INPUT
    ld1 : POINTER TO line_t;
END_VAR
''', '''IF GVL_Doom.arTmbbox[GVL_DoomC.BOXRIGHT] <= ld1^.arBbox[GVL_DoomC.BOXLEFT] OR_ELSE GVL_Doom.arTmbbox[GVL_DoomC.BOXLEFT] >= ld1^.arBbox[GVL_DoomC.BOXRIGHT] OR_ELSE GVL_Doom.arTmbbox[GVL_DoomC.BOXTOP] <= ld1^.arBbox[GVL_DoomC.BOXBOTTOM] OR_ELSE GVL_Doom.arTmbbox[GVL_DoomC.BOXBOTTOM] >= ld1^.arBbox[GVL_DoomC.BOXTOP] THEN
    PIT_CheckLine := TRUE;
    RETURN;
END_IF
IF GVL_Doom.fbGeometry.P_BoxOnLineSide(ADR(GVL_Doom.arTmbbox[0]), ld1) <> -1 THEN
    PIT_CheckLine := TRUE;
    RETURN;
END_IF
// A line has been hit
// The moving thing's destination position will cross
// the given line.
// If this should not be allowed, return false.
// If the line is special, keep track of it
// to process later if the move is proven ok.
// NOTE: specials are NOT sorted by order,
// so two special lines that are only 8 pixels apart
// could be crossed in either order.
IF ld1^.backsector = 0 THEN
    // one sided line
    PIT_CheckLine := FALSE;
    RETURN;
END_IF
IF (GVL_Doom.tmthing^.flags AND GVL_DoomC.MF_MISSILE) = 0 THEN
    IF (ld1^.flags AND GVL_DoomC.ML_BLOCKING) <> 0 THEN
        // explicitly blocking everything
        PIT_CheckLine := FALSE;
        RETURN;
    END_IF
    IF GVL_Doom.tmthing^.player = 0 AND_THEN (ld1^.flags AND GVL_DoomC.ML_BLOCKMONSTERS) <> 0 THEN
        // block monsters only
        PIT_CheckLine := FALSE;
        RETURN;
    END_IF
END_IF
// set openrange, opentop, openbottom
GVL_Doom.fbGeometry.P_LineOpening(ld1);
// adjust floor / ceiling heights
IF GVL_Doom.opentop < GVL_Doom.tmceilingz THEN
    GVL_Doom.tmceilingz := GVL_Doom.opentop;
    GVL_Doom.ceilingline := ld1;
END_IF
IF GVL_Doom.openbottom > GVL_Doom.tmfloorz THEN
    GVL_Doom.tmfloorz := GVL_Doom.openbottom;
END_IF
IF GVL_Doom.lowfloor < GVL_Doom.tmdropoffz THEN
    GVL_Doom.tmdropoffz := GVL_Doom.lowfloor;
END_IF
// if contacted a special line, add it to the list
IF ld1^.special <> 0 THEN
    IF GVL_Doom.numspechit < GVL_DoomC.MAXSPECIALCROSS THEN
        GVL_Doom.arSpechit[GVL_Doom.numspechit] := ld1;
        GVL_Doom.numspechit := GVL_Doom.numspechit + 1;
    END_IF
END_IF
PIT_CheckLine := TRUE;
''', "BOOL"),
("method", "PIT_CheckThing", '''METHOD PIT_CheckThing : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    blockdist : DINT;
    xSolid : BOOL;
    damage : DINT;
END_VAR
''', '''IF (thing^.flags AND (GVL_DoomC.MF_SOLID OR GVL_DoomC.MF_SPECIAL OR GVL_DoomC.MF_SHOOTABLE)) = 0 THEN
    PIT_CheckThing := TRUE;
    RETURN;
END_IF
blockdist := thing^.radius + GVL_Doom.tmthing^.radius;
IF ABS(thing^.x - GVL_Doom.tmx) >= blockdist OR_ELSE ABS(thing^.y - GVL_Doom.tmy) >= blockdist THEN
    // didn't hit it
    PIT_CheckThing := TRUE;
    RETURN;
END_IF
// don't clip against self
IF thing = GVL_Doom.tmthing THEN
    PIT_CheckThing := TRUE;
    RETURN;
END_IF
// check for skulls slamming into things
IF (GVL_Doom.tmthing^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
    damage := (GVL_Doom.fbDice.P_Random() MOD 8 + 1) * GVL_Doom.tmthing^.info^.damage;
    GVL_Doom.fbDamage.P_DamageMobj(thing, GVL_Doom.tmthing, GVL_Doom.tmthing, damage);
    GVL_Doom.tmthing^.flags := GVL_Doom.tmthing^.flags AND NOT GVL_DoomC.MF_SKULLFLY;
    GVL_Doom.tmthing^.momz := 0;
    GVL_Doom.tmthing^.momy := GVL_Doom.tmthing^.momz;
    GVL_Doom.tmthing^.momx := GVL_Doom.tmthing^.momy;
    GVL_Doom.fbThings.P_SetMobjState(GVL_Doom.tmthing, GVL_Doom.tmthing^.info^.spawnstate);
    // stop moving
    PIT_CheckThing := FALSE;
    RETURN;
END_IF
// missiles can hit other things
IF (GVL_Doom.tmthing^.flags AND GVL_DoomC.MF_MISSILE) <> 0 THEN
    // see if it went over / under
    IF GVL_Doom.tmthing^.z > thing^.z + thing^.height THEN
        // overhead
        PIT_CheckThing := TRUE;
        RETURN;
    END_IF
    IF GVL_Doom.tmthing^.z + GVL_Doom.tmthing^.height < thing^.z THEN
        // underneath
        PIT_CheckThing := TRUE;
        RETURN;
    END_IF
    IF GVL_Doom.tmthing^.target <> 0 AND_THEN (GVL_Doom.tmthing^.target^.kind = thing^.kind OR_ELSE (GVL_Doom.tmthing^.target^.kind = GVL_DoomC.MT_KNIGHT AND_THEN thing^.kind = GVL_DoomC.MT_BRUISER) OR_ELSE (GVL_Doom.tmthing^.target^.kind = GVL_DoomC.MT_BRUISER AND_THEN thing^.kind = GVL_DoomC.MT_KNIGHT)) THEN
        // Don't hit same species as originator.
        IF thing = GVL_Doom.tmthing^.target THEN
            PIT_CheckThing := TRUE;
            RETURN;
        END_IF
        // sdh: Add DEH_SPECIES_INFIGHTING here.  We can override the
        // through dehacked patches
        IF thing^.kind <> GVL_DoomC.MT_PLAYER THEN
            // Explode, but do no damage.
            // Let players missile other players.
            PIT_CheckThing := FALSE;
            RETURN;
        END_IF
    END_IF
    IF (thing^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
        // didn't do any damage
        PIT_CheckThing := (thing^.flags AND GVL_DoomC.MF_SOLID) = 0;
        RETURN;
    END_IF
    // damage / explode
    damage := (GVL_Doom.fbDice.P_Random() MOD 8 + 1) * GVL_Doom.tmthing^.info^.damage;
    GVL_Doom.fbDamage.P_DamageMobj(thing, GVL_Doom.tmthing, GVL_Doom.tmthing^.target, damage);
    // don't traverse any more
    PIT_CheckThing := FALSE;
    RETURN;
END_IF
// check for special pickup
IF (thing^.flags AND GVL_DoomC.MF_SPECIAL) <> 0 THEN
    xSolid := (thing^.flags AND GVL_DoomC.MF_SOLID) <> 0;
    IF (GVL_Doom.tmflags AND GVL_DoomC.MF_PICKUP) <> 0 THEN
        // can remove thing
        GVL_Doom.fbDamage.P_TouchSpecialThing(thing, GVL_Doom.tmthing);
    END_IF
    PIT_CheckThing := NOT xSolid;
    RETURN;
END_IF
PIT_CheckThing := (thing^.flags AND GVL_DoomC.MF_SOLID) = 0;
''', "BOOL"),
("method", "P_CheckPosition", '''// MOVEMENT CLIPPING
// This is purely informative, nothing is modified
// (except things picked up).
// in:
// a mobj_t (can be valid or invalid)
// a position to be checked
// (doesn't need to be related to the mobj_t->x,y)
// during:
// special things are touched if MF_PICKUP
// early out on solid lines?
// out:
// newsubsec
// floorz
// ceilingz
// tmdropoffz
// the lowest point contacted
// (monsters won't move to a dropoff)
// speciallines[]
// numspeciallines
METHOD P_CheckPosition : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
    x : DINT;
    y : DINT;
END_VAR
VAR
    xl : DINT;
    xh : DINT;
    yl : DINT;
    yh : DINT;
    bx : DINT;
    by1 : DINT;
    newsubsec : POINTER TO subsector_t;
END_VAR
''', '''GVL_Doom.tmthing := thing;
GVL_Doom.tmflags := thing^.flags;
GVL_Doom.tmx := x;
GVL_Doom.tmy := y;
GVL_Doom.arTmbbox[GVL_DoomC.BOXTOP] := y + GVL_Doom.tmthing^.radius;
GVL_Doom.arTmbbox[GVL_DoomC.BOXBOTTOM] := y - GVL_Doom.tmthing^.radius;
GVL_Doom.arTmbbox[GVL_DoomC.BOXRIGHT] := x + GVL_Doom.tmthing^.radius;
GVL_Doom.arTmbbox[GVL_DoomC.BOXLEFT] := x - GVL_Doom.tmthing^.radius;
newsubsec := GVL_Doom.fbGeometry.R_PointInSubsector(x, y);
GVL_Doom.ceilingline := 0;
// The base floor / ceiling is from the subsector
// that contains the point.
// Any contacted lines the step closer together
// will adjust them.
GVL_Doom.tmdropoffz := newsubsec^.sector^.floorheight;
GVL_Doom.tmfloorz := GVL_Doom.tmdropoffz;
GVL_Doom.tmceilingz := newsubsec^.sector^.ceilingheight;
GVL_Doom.validcount := GVL_Doom.validcount + 1;
GVL_Doom.numspechit := 0;
IF (GVL_Doom.tmflags AND GVL_DoomC.MF_NOCLIP) <> 0 THEN
    P_CheckPosition := TRUE;
    RETURN;
END_IF
// Check things first, possibly picking things up.
// The bounding box is extended by MAXRADIUS
// because mobj_ts are grouped into mapblocks
// based on their origin point, and can overlap
// into adjacent blocks by up to MAXRADIUS units.
xl := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXLEFT] - GVL_Doom.bmaporgx - GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
xh := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXRIGHT] - GVL_Doom.bmaporgx + GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
yl := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXBOTTOM] - GVL_Doom.bmaporgy - GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
yh := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXTOP] - GVL_Doom.bmaporgy + GVL_DoomC.MAXRADIUS, GVL_DoomC.MAPBLOCKSHIFT);
bx := xl;
WHILE bx <= xh DO
    by1 := yl;
    WHILE by1 <= yh DO
        IF NOT GVL_Doom.fbGeometry.P_BlockThingsIterator(bx, by1, GVL_DoomC.F_PIT_CHECK_THING) THEN
            P_CheckPosition := FALSE;
            RETURN;
        END_IF
        by1 := by1 + 1;
    END_WHILE
    bx := bx + 1;
END_WHILE
// check lines
xl := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXLEFT] - GVL_Doom.bmaporgx, GVL_DoomC.MAPBLOCKSHIFT);
xh := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXRIGHT] - GVL_Doom.bmaporgx, GVL_DoomC.MAPBLOCKSHIFT);
yl := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXBOTTOM] - GVL_Doom.bmaporgy, GVL_DoomC.MAPBLOCKSHIFT);
yh := DoomShr(GVL_Doom.arTmbbox[GVL_DoomC.BOXTOP] - GVL_Doom.bmaporgy, GVL_DoomC.MAPBLOCKSHIFT);
bx := xl;
WHILE bx <= xh DO
    by1 := yl;
    WHILE by1 <= yh DO
        IF NOT GVL_Doom.fbGeometry.P_BlockLinesIterator(bx, by1, GVL_DoomC.F_PIT_CHECK_LINE) THEN
            P_CheckPosition := FALSE;
            RETURN;
        END_IF
        by1 := by1 + 1;
    END_WHILE
    bx := bx + 1;
END_WHILE
P_CheckPosition := TRUE;
''', "BOOL"),
("method", "P_TryMove", '''// Attempt to move to a new position,
// crossing special lines unless MF_TELEPORT is set.
METHOD P_TryMove : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
    x : DINT;
    y : DINT;
END_VAR
VAR
    oldx : DINT;
    oldy : DINT;
    side : DINT;
    oldside : DINT;
    ld1 : POINTER TO line_t;
    nT1 : DINT;
END_VAR
''', '''GVL_Doom.xFloatok := FALSE;
IF NOT P_CheckPosition(thing, x, y) THEN
    // solid wall or thing
    P_TryMove := FALSE;
    RETURN;
END_IF
IF (thing^.flags AND GVL_DoomC.MF_NOCLIP) = 0 THEN
    IF GVL_Doom.tmceilingz - GVL_Doom.tmfloorz < thing^.height THEN
        // doesn't fit
        P_TryMove := FALSE;
        RETURN;
    END_IF
    GVL_Doom.xFloatok := TRUE;
    IF (thing^.flags AND GVL_DoomC.MF_TELEPORT) = 0 AND_THEN GVL_Doom.tmceilingz - thing^.z < thing^.height THEN
        // mobj must lower itself to fit
        P_TryMove := FALSE;
        RETURN;
    END_IF
    IF (thing^.flags AND GVL_DoomC.MF_TELEPORT) = 0 AND_THEN GVL_Doom.tmfloorz - thing^.z > 24 * GVL_DoomC.FRACUNIT THEN
        // too big a step up
        P_TryMove := FALSE;
        RETURN;
    END_IF
    IF (thing^.flags AND (GVL_DoomC.MF_DROPOFF OR GVL_DoomC.MF_FLOAT)) = 0 AND_THEN GVL_Doom.tmfloorz - GVL_Doom.tmdropoffz > 24 * GVL_DoomC.FRACUNIT THEN
        // don't stand over a dropoff
        P_TryMove := FALSE;
        RETURN;
    END_IF
END_IF
// the move is ok,
// so link the thing into its new position
GVL_Doom.fbGeometry.P_UnsetThingPosition(thing);
oldx := thing^.x;
oldy := thing^.y;
thing^.floorz := GVL_Doom.tmfloorz;
thing^.ceilingz := GVL_Doom.tmceilingz;
thing^.x := x;
thing^.y := y;
GVL_Doom.fbGeometry.P_SetThingPosition(thing);
// if any special lines were hit, do the effect
IF (thing^.flags AND (GVL_DoomC.MF_TELEPORT OR GVL_DoomC.MF_NOCLIP)) = 0 THEN
    WHILE TRUE DO
        nT1 := GVL_Doom.numspechit;
        GVL_Doom.numspechit := GVL_Doom.numspechit - 1;
        IF NOT (nT1 <> 0) THEN
            EXIT;
        END_IF
        // see if the line was crossed
        ld1 := GVL_Doom.arSpechit[GVL_Doom.numspechit];
        side := GVL_Doom.fbGeometry.P_PointOnLineSide(thing^.x, thing^.y, ld1);
        oldside := GVL_Doom.fbGeometry.P_PointOnLineSide(oldx, oldy, ld1);
        IF side <> oldside THEN
            IF ld1^.special <> 0 THEN
                GVL_Doom.fbSpecials.P_CrossSpecialLine(ld1^.nIndex, oldside, thing);
            END_IF
        END_IF
    END_WHILE
END_IF
P_TryMove := TRUE;
''', "BOOL"),
("method", "P_ThingHeightClip", '''// Takes a valid thing and adjusts the thing->floorz,
// thing->ceilingz, and possibly thing->z.
// This is called for all nearby monsters
// whenever a sector changes height.
// If the thing doesn't fit,
// the z will be set to the lowest value
// and false will be returned.
METHOD P_ThingHeightClip : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    xOnfloor : BOOL;
END_VAR
''', '''xOnfloor := thing^.z = thing^.floorz;
P_CheckPosition(thing, thing^.x, thing^.y);
// what about stranding a monster partially off an edge?
thing^.floorz := GVL_Doom.tmfloorz;
thing^.ceilingz := GVL_Doom.tmceilingz;
IF xOnfloor THEN
    // walking monsters rise and fall with the floor
    thing^.z := thing^.floorz;
ELSE
    // don't adjust a floating monster unless forced to
    IF thing^.z + thing^.height > thing^.ceilingz THEN
        thing^.z := thing^.ceilingz - thing^.height;
    END_IF
END_IF
IF thing^.ceilingz - thing^.floorz < thing^.height THEN
    P_ThingHeightClip := FALSE;
    RETURN;
END_IF
P_ThingHeightClip := TRUE;
''', "BOOL"),
("method", "P_HitSlideLine", '''// Adjusts the xmove / ymove
// so that the next move will slide along the wall.
METHOD P_HitSlideLine
VAR_INPUT
    ld1 : POINTER TO line_t;
END_VAR
VAR
    side : DINT;
    lineangle : DWORD;
    moveangle : DWORD;
    deltaangle : DWORD;
    movelen : DINT;
    newlen : DINT;
END_VAR
''', '''IF ld1^.slopetype = GVL_DoomC.ST_HORIZONTAL THEN
    GVL_Doom.tmymove := 0;
    RETURN;
END_IF
IF ld1^.slopetype = GVL_DoomC.ST_VERTICAL THEN
    GVL_Doom.tmxmove := 0;
    RETURN;
END_IF
side := GVL_Doom.fbGeometry.P_PointOnLineSide(GVL_Doom.slidemo^.x, GVL_Doom.slidemo^.y, ld1);
lineangle := GVL_Doom.fbGeometry.R_PointToAngle2(0, 0, ld1^.dx, ld1^.dy);
IF side = 1 THEN
    lineangle := lineangle + GVL_DoomC.ANG180;
END_IF
moveangle := GVL_Doom.fbGeometry.R_PointToAngle2(0, 0, GVL_Doom.tmxmove, GVL_Doom.tmymove);
deltaangle := moveangle - lineangle;
IF deltaangle > GVL_DoomC.ANG180 THEN
    deltaangle := deltaangle + GVL_DoomC.ANG180;
END_IF
lineangle := SHR(lineangle, GVL_DoomC.ANGLETOFINESHIFT);
deltaangle := SHR(deltaangle, GVL_DoomC.ANGLETOFINESHIFT);
movelen := GVL_Doom.fbGeometry.P_AproxDistance(GVL_Doom.tmxmove, GVL_Doom.tmymove);
newlen := DoomMul(movelen, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(deltaangle)]);
GVL_Doom.tmxmove := DoomMul(newlen, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(lineangle)]);
GVL_Doom.tmymove := DoomMul(newlen, GVL_Doom.arFinesine[DWORD_TO_DINT(lineangle)]);
''', None),
("method", "PTR_AimTraverse", '''// Sets linetaget and aimslope when a target is aimed at.
METHOD PTR_AimTraverse : BOOL
VAR_INPUT
    in : POINTER TO intercept_t;
END_VAR
VAR
    li : POINTER TO line_t;
    th : POINTER TO mobj_t;
    slope : DINT;
    thingtopslope : DINT;
    thingbottomslope : DINT;
    dist : DINT;
END_VAR
''', '''IF in^.xIsaline THEN
    li := in^.line;
    IF (li^.flags AND GVL_DoomC.ML_TWOSIDED) = 0 THEN
        // stop
        PTR_AimTraverse := FALSE;
        RETURN;
    END_IF
    // Crosses a two sided line.
    // A two sided line will restrict
    // the possible target ranges.
    GVL_Doom.fbGeometry.P_LineOpening(li);
    IF GVL_Doom.openbottom >= GVL_Doom.opentop THEN
        // stop
        PTR_AimTraverse := FALSE;
        RETURN;
    END_IF
    dist := DoomMul(GVL_Doom.attackrange, in^.frac);
    IF li^.backsector = 0 OR_ELSE li^.frontsector^.floorheight <> li^.backsector^.floorheight THEN
        slope := DoomDiv(GVL_Doom.openbottom - GVL_Doom.shootz, dist);
        IF slope > GVL_Doom.bottomslope THEN
            GVL_Doom.bottomslope := slope;
        END_IF
    END_IF
    IF li^.backsector = 0 OR_ELSE li^.frontsector^.ceilingheight <> li^.backsector^.ceilingheight THEN
        slope := DoomDiv(GVL_Doom.opentop - GVL_Doom.shootz, dist);
        IF slope < GVL_Doom.topslope THEN
            GVL_Doom.topslope := slope;
        END_IF
    END_IF
    IF GVL_Doom.topslope <= GVL_Doom.bottomslope THEN
        // stop
        PTR_AimTraverse := FALSE;
        RETURN;
    END_IF
    // shot continues
    PTR_AimTraverse := TRUE;
    RETURN;
END_IF
// shoot a thing
th := in^.thing;
IF th = GVL_Doom.shootthing THEN
    // can't shoot self
    PTR_AimTraverse := TRUE;
    RETURN;
END_IF
IF (th^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    // corpse or something
    PTR_AimTraverse := TRUE;
    RETURN;
END_IF
// check angles to see if the thing can be aimed at
dist := DoomMul(GVL_Doom.attackrange, in^.frac);
thingtopslope := DoomDiv(th^.z + th^.height - GVL_Doom.shootz, dist);
IF thingtopslope < GVL_Doom.bottomslope THEN
    // shot over the thing
    PTR_AimTraverse := TRUE;
    RETURN;
END_IF
thingbottomslope := DoomDiv(th^.z - GVL_Doom.shootz, dist);
IF thingbottomslope > GVL_Doom.topslope THEN
    // shot under the thing
    PTR_AimTraverse := TRUE;
    RETURN;
END_IF
// this thing can be hit!
IF thingtopslope > GVL_Doom.topslope THEN
    thingtopslope := GVL_Doom.topslope;
END_IF
IF thingbottomslope < GVL_Doom.bottomslope THEN
    thingbottomslope := GVL_Doom.bottomslope;
END_IF
GVL_Doom.aimslope := (thingtopslope + thingbottomslope) / 2;
GVL_Doom.linetarget := th;
// don't go any farther
PTR_AimTraverse := FALSE;
''', "BOOL"),
("method", "P_AimLineAttack", '''METHOD P_AimLineAttack : DINT
VAR_INPUT
    t1 : POINTER TO mobj_t;
    angle : DWORD;
    distance : DINT;
END_VAR
VAR
    x2 : DINT;
    y2 : DINT;
END_VAR
''', '''t1 := GVL_Doom.fbThings.P_SubstNullMobj(t1);
angle := SHR(angle, GVL_DoomC.ANGLETOFINESHIFT);
GVL_Doom.shootthing := t1;
x2 := t1^.x + DoomShr(distance, GVL_DoomC.FRACBITS) * GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(angle)];
y2 := t1^.y + DoomShr(distance, GVL_DoomC.FRACBITS) * GVL_Doom.arFinesine[DWORD_TO_DINT(angle)];
GVL_Doom.shootz := t1^.z + DoomShr(t1^.height, 1) + 8 * GVL_DoomC.FRACUNIT;
// can't shoot outside view angles
GVL_Doom.topslope := 40960;
GVL_Doom.bottomslope := -40960;
GVL_Doom.attackrange := distance;
GVL_Doom.linetarget := 0;
GVL_Doom.fbGeometry.P_PathTraverse(t1^.x, t1^.y, x2, y2, 3, GVL_DoomC.F_PTR_AIM_TRAVERSE);
IF GVL_Doom.linetarget <> 0 THEN
    P_AimLineAttack := GVL_Doom.aimslope;
    RETURN;
END_IF
P_AimLineAttack := 0;
''', "DINT"),
("method", "P_LineAttack", '''// If damage == 0, it is just a test trace
// that will leave linetarget set.
METHOD P_LineAttack
VAR_INPUT
    t1 : POINTER TO mobj_t;
    angle : DWORD;
    distance : DINT;
    slope : DINT;
    damage : DINT;
END_VAR
VAR
    x2 : DINT;
    y2 : DINT;
END_VAR
''', '''angle := SHR(angle, GVL_DoomC.ANGLETOFINESHIFT);
GVL_Doom.shootthing := t1;
GVL_Doom.la_damage := damage;
x2 := t1^.x + DoomShr(distance, GVL_DoomC.FRACBITS) * GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(angle)];
y2 := t1^.y + DoomShr(distance, GVL_DoomC.FRACBITS) * GVL_Doom.arFinesine[DWORD_TO_DINT(angle)];
GVL_Doom.shootz := t1^.z + DoomShr(t1^.height, 1) + 8 * GVL_DoomC.FRACUNIT;
GVL_Doom.attackrange := distance;
GVL_Doom.aimslope := slope;
GVL_Doom.fbGeometry.P_PathTraverse(t1^.x, t1^.y, x2, y2, 3, GVL_DoomC.F_PTR_SHOOT_TRAVERSE);
''', None),
("method", "PTR_UseTraverse", '''METHOD PTR_UseTraverse : BOOL
VAR_INPUT
    in : POINTER TO intercept_t;
END_VAR
VAR
    side : DINT;
END_VAR
''', '''IF in^.line^.special = 0 THEN
    GVL_Doom.fbGeometry.P_LineOpening(in^.line);
    IF GVL_Doom.openrange <= 0 THEN
        GVL_Doom.fbSounds.S_StartSound(ADR(GVL_Doom.usething^), GVL_DoomC.SFX_NOWAY);
        // can't use through a wall
        PTR_UseTraverse := FALSE;
        RETURN;
    END_IF
    // not a special line, but keep checking
    PTR_UseTraverse := TRUE;
    RETURN;
END_IF
side := 0;
IF GVL_Doom.fbGeometry.P_PointOnLineSide(GVL_Doom.usething^.x, GVL_Doom.usething^.y, in^.line) = 1 THEN
    side := 1;
END_IF
// return false;  // don't use back side
GVL_Doom.fbSwitches.P_UseSpecialLine(GVL_Doom.usething, in^.line, side);
// can't use for than one special line in a row
PTR_UseTraverse := FALSE;
''', "BOOL"),
("method", "P_UseLines", '''// Looks for special lines in front of the player to activate.
METHOD P_UseLines
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    angle : DINT;
    x1 : DINT;
    y1 : DINT;
    x2 : DINT;
    y2 : DINT;
END_VAR
''', '''GVL_Doom.usething := player^.mo;
angle := DWORD_TO_DINT(SHR(player^.mo^.angle, GVL_DoomC.ANGLETOFINESHIFT));
x1 := player^.mo^.x;
y1 := player^.mo^.y;
x2 := x1 + DoomShr(GVL_DoomC.USERANGE, GVL_DoomC.FRACBITS) * GVL_Doom.arFinesine[2048 + angle];
y2 := y1 + DoomShr(GVL_DoomC.USERANGE, GVL_DoomC.FRACBITS) * GVL_Doom.arFinesine[angle];
GVL_Doom.fbGeometry.P_PathTraverse(x1, y1, x2, y2, GVL_DoomC.PT_ADDLINES, GVL_DoomC.F_PTR_USE_TRAVERSE);
''', None),
("method", "PIT_RadiusAttack", '''// "bombsource" is the creature
// that caused the explosion at "bombspot".
METHOD PIT_RadiusAttack : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    dx : DINT;
    dy : DINT;
    dist : DINT;
    nT1 : DINT;
END_VAR
''', '''IF (thing^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    PIT_RadiusAttack := TRUE;
    RETURN;
END_IF
// Boss spider and cyborg
// take no damage from concussion.
IF thing^.kind = GVL_DoomC.MT_CYBORG OR_ELSE thing^.kind = GVL_DoomC.MT_SPIDER THEN
    PIT_RadiusAttack := TRUE;
    RETURN;
END_IF
dx := ABS(thing^.x - GVL_Doom.bombspot^.x);
dy := ABS(thing^.y - GVL_Doom.bombspot^.y);
IF dx > dy THEN
    nT1 := dx;
ELSE
    nT1 := dy;
END_IF
dist := nT1;
dist := DoomShr(dist - thing^.radius, GVL_DoomC.FRACBITS);
IF dist < 0 THEN
    dist := 0;
END_IF
IF dist >= GVL_Doom.bombdamage THEN
    // out of range
    PIT_RadiusAttack := TRUE;
    RETURN;
END_IF
IF GVL_Doom.fbSight.P_CheckSight(thing, GVL_Doom.bombspot) THEN
    // must be in direct path
    GVL_Doom.fbDamage.P_DamageMobj(thing, GVL_Doom.bombspot, GVL_Doom.bombsource, GVL_Doom.bombdamage - dist);
END_IF
PIT_RadiusAttack := TRUE;
''', "BOOL"),
("method", "P_RadiusAttack", '''// Source is the creature that caused the explosion at spot.
METHOD P_RadiusAttack
VAR_INPUT
    spot : POINTER TO mobj_t;
    source : POINTER TO mobj_t;
    damage : DINT;
END_VAR
VAR
    x : DINT;
    y : DINT;
    xl : DINT;
    xh : DINT;
    yl : DINT;
    yh : DINT;
    dist : DINT;
END_VAR
''', '''dist := (damage + GVL_DoomC.MAXRADIUS) * GVL_DoomC.FRACUNIT;
yh := DoomShr(spot^.y + dist - GVL_Doom.bmaporgy, GVL_DoomC.MAPBLOCKSHIFT);
yl := DoomShr(spot^.y - dist - GVL_Doom.bmaporgy, GVL_DoomC.MAPBLOCKSHIFT);
xh := DoomShr(spot^.x + dist - GVL_Doom.bmaporgx, GVL_DoomC.MAPBLOCKSHIFT);
xl := DoomShr(spot^.x - dist - GVL_Doom.bmaporgx, GVL_DoomC.MAPBLOCKSHIFT);
GVL_Doom.bombspot := spot;
GVL_Doom.bombsource := source;
GVL_Doom.bombdamage := damage;
y := yl;
WHILE y <= yh DO
    x := xl;
    WHILE x <= xh DO
        GVL_Doom.fbGeometry.P_BlockThingsIterator(x, y, GVL_DoomC.F_PIT_RADIUS_ATTACK);
        x := x + 1;
    END_WHILE
    y := y + 1;
END_WHILE
''', None),
("method", "PIT_ChangeSector", '''METHOD PIT_ChangeSector : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
END_VAR
VAR
    mo : POINTER TO mobj_t;
END_VAR
''', '''IF P_ThingHeightClip(thing) THEN
    // keep checking
    PIT_ChangeSector := TRUE;
    RETURN;
END_IF
// crunch bodies to giblets
IF thing^.health <= 0 THEN
    GVL_Doom.fbThings.P_SetMobjState(thing, GVL_DoomC.S_GIBS);
    thing^.flags := thing^.flags AND NOT GVL_DoomC.MF_SOLID;
    thing^.height := 0;
    thing^.radius := 0;
    // keep checking
    PIT_ChangeSector := TRUE;
    RETURN;
END_IF
// crunch dropped items
IF (thing^.flags AND GVL_DoomC.MF_DROPPED) <> 0 THEN
    GVL_Doom.fbThings.P_RemoveMobj(thing);
    // keep checking
    PIT_ChangeSector := TRUE;
    RETURN;
END_IF
IF (thing^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    // assume it is bloody gibs or something
    PIT_ChangeSector := TRUE;
    RETURN;
END_IF
GVL_Doom.xNofit := TRUE;
IF GVL_Doom.xCrushchange AND_THEN GVL_Doom.leveltime MOD 4 = 0 THEN
    GVL_Doom.fbDamage.P_DamageMobj(thing, 0, 0, 10);
    // spray blood in a random direction
    mo := GVL_Doom.fbThings.P_SpawnMobj(thing^.x, thing^.y, thing^.z + thing^.height / 2, GVL_DoomC.MT_BLOOD);
    mo^.momx := GVL_Doom.fbDice.P_SubRandom() * 4096;
    mo^.momy := GVL_Doom.fbDice.P_SubRandom() * 4096;
END_IF
// keep checking (crush other things)
PIT_ChangeSector := TRUE;
''', "BOOL"),
("method", "P_ChangeSector", '''METHOD P_ChangeSector : BOOL
VAR_INPUT
    sector : POINTER TO sector_t;
    xCrunch : BOOL;
END_VAR
VAR
    x : DINT;
    y : DINT;
END_VAR
''', '''GVL_Doom.xNofit := FALSE;
GVL_Doom.xCrushchange := xCrunch;
// re-check heights for all things near the moving sector
x := sector^.arBlockbox[GVL_DoomC.BOXLEFT];
WHILE x <= sector^.arBlockbox[GVL_DoomC.BOXRIGHT] DO
    y := sector^.arBlockbox[GVL_DoomC.BOXBOTTOM];
    WHILE y <= sector^.arBlockbox[GVL_DoomC.BOXTOP] DO
        GVL_Doom.fbGeometry.P_BlockThingsIterator(x, y, GVL_DoomC.F_PIT_CHANGE_SECTOR);
        y := y + 1;
    END_WHILE
    x := x + 1;
END_WHILE
P_ChangeSector := GVL_Doom.xNofit;
''', "BOOL"),
("method", "PTR_SlideTraverse", '''METHOD PTR_SlideTraverse : BOOL
VAR_INPUT
    in : POINTER TO intercept_t;
END_VAR
VAR
    li : POINTER TO line_t;
END_VAR
''', '''IF NOT in^.xIsaline THEN
    GVL_Doom.sError := 'PTR_SlideTraverse: not a line?';
    RETURN;
END_IF
li := in^.line;
IF (li^.flags AND GVL_DoomC.ML_TWOSIDED) = 0 THEN
    IF GVL_Doom.fbGeometry.P_PointOnLineSide(GVL_Doom.slidemo^.x, GVL_Doom.slidemo^.y, li) <> 0 THEN
        // don't hit the back side
        PTR_SlideTraverse := TRUE;
        RETURN;
    END_IF
ELSE
    // set openrange, opentop, openbottom
    GVL_Doom.fbGeometry.P_LineOpening(li);
    // it fits, the mobj is not too high and it is not too big a step up:
    // this line doesn't block movement
    IF GVL_Doom.openrange >= GVL_Doom.slidemo^.height AND_THEN GVL_Doom.opentop - GVL_Doom.slidemo^.z >= GVL_Doom.slidemo^.height AND_THEN GVL_Doom.openbottom - GVL_Doom.slidemo^.z <= 24 * GVL_DoomC.FRACUNIT THEN
        PTR_SlideTraverse := TRUE;
        RETURN;
    END_IF
END_IF
// the line does block movement,
// see if it is closer than best so far
IF in^.frac < GVL_Doom.bestslidefrac THEN
    GVL_Doom.secondslidefrac := GVL_Doom.bestslidefrac;
    GVL_Doom.secondslideline := GVL_Doom.bestslideline;
    GVL_Doom.bestslidefrac := in^.frac;
    GVL_Doom.bestslideline := li;
END_IF
// stop
PTR_SlideTraverse := FALSE;
''', "BOOL"),
("method", "P_StairStep", '''// the move most have hit the middle, so stairstep
METHOD P_StairStep
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''IF NOT P_TryMove(mo, mo^.x, mo^.y + mo^.momy) THEN
    P_TryMove(mo, mo^.x + mo^.momx, mo^.y);
END_IF
''', None),
("method", "P_SlideMove", '''// The momx / momy move is bad, so try to slide
// along a wall.
// Find the first line hit, move flush to it,
// and slide along it
// This is a kludgy mess.
METHOD P_SlideMove
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    leadx : DINT;
    leady : DINT;
    trailx : DINT;
    traily : DINT;
    newx : DINT;
    newy : DINT;
    hitcount : DINT;
END_VAR
''', '''GVL_Doom.slidemo := mo;
// don't loop forever
FOR hitcount := 0 TO 1 DO
    // trace along the three leading corners
    IF mo^.momx > 0 THEN
        leadx := mo^.x + mo^.radius;
        trailx := mo^.x - mo^.radius;
    ELSE
        leadx := mo^.x - mo^.radius;
        trailx := mo^.x + mo^.radius;
    END_IF
    IF mo^.momy > 0 THEN
        leady := mo^.y + mo^.radius;
        traily := mo^.y - mo^.radius;
    ELSE
        leady := mo^.y - mo^.radius;
        traily := mo^.y + mo^.radius;
    END_IF
    GVL_Doom.bestslidefrac := GVL_DoomC.FRACUNIT + 1;
    GVL_Doom.fbGeometry.P_PathTraverse(leadx, leady, leadx + mo^.momx, leady + mo^.momy, GVL_DoomC.PT_ADDLINES, GVL_DoomC.F_PTR_SLIDE_TRAVERSE);
    GVL_Doom.fbGeometry.P_PathTraverse(trailx, leady, trailx + mo^.momx, leady + mo^.momy, GVL_DoomC.PT_ADDLINES, GVL_DoomC.F_PTR_SLIDE_TRAVERSE);
    GVL_Doom.fbGeometry.P_PathTraverse(leadx, traily, leadx + mo^.momx, traily + mo^.momy, GVL_DoomC.PT_ADDLINES, GVL_DoomC.F_PTR_SLIDE_TRAVERSE);
    // move up to the wall
    IF GVL_Doom.bestslidefrac = GVL_DoomC.FRACUNIT + 1 THEN
        P_StairStep(mo);
        RETURN;
    END_IF
    // fudge a bit to make sure it doesn't hit
    GVL_Doom.bestslidefrac := GVL_Doom.bestslidefrac - 2048;
    IF GVL_Doom.bestslidefrac > 0 THEN
        newx := DoomMul(mo^.momx, GVL_Doom.bestslidefrac);
        newy := DoomMul(mo^.momy, GVL_Doom.bestslidefrac);
        IF NOT P_TryMove(mo, mo^.x + newx, mo^.y + newy) THEN
            P_StairStep(mo);
            RETURN;
        END_IF
    END_IF
    // Now continue along the wall.
    // First calculate remainder.
    GVL_Doom.bestslidefrac := GVL_DoomC.FRACUNIT - (GVL_Doom.bestslidefrac + 2048);
    IF GVL_Doom.bestslidefrac > GVL_DoomC.FRACUNIT THEN
        GVL_Doom.bestslidefrac := GVL_DoomC.FRACUNIT;
    END_IF
    IF GVL_Doom.bestslidefrac <= 0 THEN
        RETURN;
    END_IF
    GVL_Doom.tmxmove := DoomMul(mo^.momx, GVL_Doom.bestslidefrac);
    GVL_Doom.tmymove := DoomMul(mo^.momy, GVL_Doom.bestslidefrac);
    // clip the moves
    P_HitSlideLine(GVL_Doom.bestslideline);
    mo^.momx := GVL_Doom.tmxmove;
    mo^.momy := GVL_Doom.tmymove;
    IF P_TryMove(mo, mo^.x + GVL_Doom.tmxmove, mo^.y + GVL_Doom.tmymove) THEN
        RETURN;
    END_IF
END_FOR
P_StairStep(mo);
''', None),
("method", "P_ShotContinues", '''// Does the shot go through this two sided line?
METHOD P_ShotContinues : BOOL
VAR_INPUT
    li : POINTER TO line_t;
    dist : DINT;
END_VAR
''', '''// e6y: emulation of missed back side on two-sided lines.
// backsector can be NULL when emulating missing back side.
IF li^.backsector = 0 OR_ELSE li^.frontsector^.floorheight <> li^.backsector^.floorheight THEN
    IF DoomDiv(GVL_Doom.openbottom - GVL_Doom.shootz, dist) > GVL_Doom.aimslope THEN
        P_ShotContinues := FALSE;
        RETURN;
    END_IF
END_IF
IF li^.backsector = 0 OR_ELSE li^.frontsector^.ceilingheight <> li^.backsector^.ceilingheight THEN
    IF DoomDiv(GVL_Doom.opentop - GVL_Doom.shootz, dist) < GVL_Doom.aimslope THEN
        P_ShotContinues := FALSE;
        RETURN;
    END_IF
END_IF
P_ShotContinues := TRUE;
''', "BOOL"),
("method", "PTR_ShootTraverse", '''METHOD PTR_ShootTraverse : BOOL
VAR_INPUT
    in : POINTER TO intercept_t;
END_VAR
VAR
    x : DINT;
    y : DINT;
    z : DINT;
    frac : DINT;
    li : POINTER TO line_t;
    th : POINTER TO mobj_t;
    dist : DINT;
    thingtopslope : DINT;
    thingbottomslope : DINT;
END_VAR
''', '''IF in^.xIsaline THEN
    li := in^.line;
    IF li^.special <> 0 THEN
        GVL_Doom.fbSpecials.P_ShootSpecialLine(GVL_Doom.shootthing, li);
    END_IF
    IF (li^.flags AND GVL_DoomC.ML_TWOSIDED) <> 0 THEN
        // crosses a two sided line
        GVL_Doom.fbGeometry.P_LineOpening(li);
        dist := DoomMul(GVL_Doom.attackrange, in^.frac);
        IF P_ShotContinues(li, dist) THEN
            PTR_ShootTraverse := TRUE;
            RETURN;
        END_IF
    END_IF
    // hit line
    // position a bit closer
    frac := in^.frac - DoomDiv(4 * GVL_DoomC.FRACUNIT, GVL_Doom.attackrange);
    x := GVL_Doom.trace.x + DoomMul(GVL_Doom.trace.dx, frac);
    y := GVL_Doom.trace.y + DoomMul(GVL_Doom.trace.dy, frac);
    z := GVL_Doom.shootz + DoomMul(GVL_Doom.aimslope, DoomMul(frac, GVL_Doom.attackrange));
    IF INT_TO_DINT(li^.frontsector^.ceilingpic) = GVL_Doom.skyflatnum THEN
        // don't shoot the sky!
        IF z > li^.frontsector^.ceilingheight THEN
            PTR_ShootTraverse := FALSE;
            RETURN;
        END_IF
        // it's a sky hack wall
        IF li^.backsector <> 0 AND_THEN INT_TO_DINT(li^.backsector^.ceilingpic) = GVL_Doom.skyflatnum THEN
            PTR_ShootTraverse := FALSE;
            RETURN;
        END_IF
    END_IF
    // Spawn bullet puffs.
    GVL_Doom.fbThings.P_SpawnPuff(x, y, z);
    // don't go any farther
    PTR_ShootTraverse := FALSE;
    RETURN;
END_IF
// shoot a thing
th := in^.thing;
IF th = GVL_Doom.shootthing THEN
    // can't shoot self
    PTR_ShootTraverse := TRUE;
    RETURN;
END_IF
IF (th^.flags AND GVL_DoomC.MF_SHOOTABLE) = 0 THEN
    // corpse or something
    PTR_ShootTraverse := TRUE;
    RETURN;
END_IF
// check angles to see if the thing can be aimed at
dist := DoomMul(GVL_Doom.attackrange, in^.frac);
thingtopslope := DoomDiv(th^.z + th^.height - GVL_Doom.shootz, dist);
IF thingtopslope < GVL_Doom.aimslope THEN
    // shot over the thing
    PTR_ShootTraverse := TRUE;
    RETURN;
END_IF
thingbottomslope := DoomDiv(th^.z - GVL_Doom.shootz, dist);
IF thingbottomslope > GVL_Doom.aimslope THEN
    // shot under the thing
    PTR_ShootTraverse := TRUE;
    RETURN;
END_IF
// hit thing
// position a bit closer
frac := in^.frac - DoomDiv(10 * GVL_DoomC.FRACUNIT, GVL_Doom.attackrange);
x := GVL_Doom.trace.x + DoomMul(GVL_Doom.trace.dx, frac);
y := GVL_Doom.trace.y + DoomMul(GVL_Doom.trace.dy, frac);
z := GVL_Doom.shootz + DoomMul(GVL_Doom.aimslope, DoomMul(frac, GVL_Doom.attackrange));
// Spawn bullet puffs or blod spots,
// depending on target type.
IF (in^.thing^.flags AND GVL_DoomC.MF_NOBLOOD) <> 0 THEN
    GVL_Doom.fbThings.P_SpawnPuff(x, y, z);
ELSE
    GVL_Doom.fbThings.P_SpawnBlood(x, y, z, GVL_Doom.la_damage);
END_IF
IF GVL_Doom.la_damage <> 0 THEN
    GVL_Doom.fbDamage.P_DamageMobj(th, GVL_Doom.shootthing, GVL_Doom.shootthing, GVL_Doom.la_damage);
END_IF
// don't go any farther
PTR_ShootTraverse := FALSE;
''', "BOOL"),
("fb", "FB_DoomRender", '''// Step 3: DOOM's 3D renderer: walls, floors, sky, monsters, items and weapon.
// Translated from id Software's r_*.c (GPL version 2). Calculates every pixel
// of the 3D view, 256 colors, straight into the game's screen.
// Numbers called n... with 16 binary places: 65536 = 1. Angles: DWORD, a full
// circle is 2^32. Colors of 32 brightness steps come from the COLORMAP lump.
// Note for changes: put a sum that can overflow in a 32 bit variable before
// shifting or comparing it, a 64 bit PLC may keep the extra bits otherwise.
FUNCTION_BLOCK FB_DoomRender
VAR_OUTPUT
    xReady : BOOL; // textures and sprites are prepared
    nWalls : DINT; // drawn in the last view
    nFlats : DINT;
    nShown : DINT; // sprites
END_VAR
VAR CONSTANT
    ANG90 : DWORD := 16#40000000;
    ANG180 : DWORD := 16#80000000;
    ANG270 : DWORD := 16#C0000000;
    SIGN : DWORD := 16#80000000;
    ROW : DINT := 328; // bytes per floor in arbTop and arbBottom
    MAX_FLATS : DINT := 256;
    MAX_WALLS : DINT := 256;
    MAX_VISIBLE : DINT := 128;
    MAX_SPRITES : DINT := 160;
    MAX_CLIP : DINT := 32767;
    MAX_TEXTURES : DINT := 1024;
    MAX_COLUMNS : DINT := 131072;
    CLIP_NONE : DINT := 0; // fixed parts of ariClip: always -1
    CLIP_HEIGHT : DINT := 320; // always the height of the view
    CLIP_BOTTOM : DINT := 640; // for the sprite being drawn
    CLIP_TOP : DINT := 960;
    CLIP_FREE : DINT := 1280;
END_VAR
VAR
    pLink : POINTER TO ST_DoomLink;
    pWad : POINTER TO BYTE;
    pSine : POINTER TO DINT;
    pTangent : POINTER TO DINT;
    pArcTan : POINTER TO DWORD;
    pSectors : POINTER TO ST_DoomSector;
    pSides : POINTER TO ST_DoomSide;

    // ---- textures and sprites
    nStep : DINT;
    nTextures : DINT;
    nTexture1 : DINT;
    nTexLump1 : DINT;
    nTexLump2 : DINT;
    nPatchNames : DINT;
    nColumns : DINT;
    nFree : DINT; // first free byte behind the WAD, for walls made of several patches
    arnTexHeight : ARRAY[0..1023] OF DINT;
    arnTexMask : ARRAY[0..1023] OF DINT;
    arnTexFirst : ARRAY[0..1023] OF DINT; // first column in arnColumn
    arnColumn : ARRAY[0..131071] OF DINT; // position of the pixels behind pWad
    arbCount : ARRAY[0..1023] OF BYTE;
    nFirstFlat : DINT;
    nFlatLumps : DINT;
    nColorMap : DINT; // position of COLORMAP
    arnSprFrame : ARRAY[0..40959] OF DINT; // (sprite * 32 + frame) * 8 + rotation: position of the patch, 0 = none
    arxSprMirror : ARRAY[0..40959] OF BOOL;
    arxSprTurns : ARRAY[0..5119] OF BOOL; // 8 different pictures

    // ---- level
    nLevel : DINT;
    pVertex : POINTER TO INT;
    pSegs : POINTER TO ST_MapSeg;
    pSubs : POINTER TO WORD;
    pNodes : POINTER TO ST_MapNode;
    pLines : POINTER TO ST_MapLine;
    nNodes : DINT;

    // ---- size of the view
    nBlocks : DINT;
    nDetail : DINT;
    nWidth : DINT;
    nHeight : DINT;
    nCenterX : DINT;
    nCenterY : DINT;
    nCenterXFrac : DINT;
    nCenterYFrac : DINT;
    nWeaponScale : DINT;
    nWeaponStep : DINT;
    pFirst : POINTER TO BYTE; // top left pixel of the view
    dwClipAngle : DWORD;
    dwClipTwice : DWORD;
    arnAngleToX : ARRAY[0..4095] OF DINT;
    ardwXToAngle : ARRAY[0..320] OF DWORD;
    arnRowSlope : ARRAY[0..199] OF DINT;
    arnDistScale : ARRAY[0..319] OF DINT;
    arnWallLight : ARRAY[0..767] OF DINT; // 16 light levels x 48 distances
    arnFlatLight : ARRAY[0..2047] OF DINT; // 16 x 128

    // ---- this view
    nViewX : DINT;
    nViewY : DINT;
    nViewZ : DINT;
    dwViewAngle : DWORD;
    nViewSin : DINT;
    nViewCos : DINT;
    nExtraLight : DINT;
    nFixed : DINT; // light table for everything, 0 = off
    nSkyFlat : DINT;
    arnStack : ARRAY[0..511] OF DINT;
    arxSectorDone : ARRAY[0..8191] OF BOOL;
    arnSolidFirst : ARRAY[0..129] OF DINT; // finished parts of the screen
    arnSolidLast : ARRAY[0..129] OF DINT;
    nSolid : DINT;
    ariClip : ARRAY[0..32767] OF INT;
    nClip : DINT;
    arnFloorClip : ARRAY[0..319] OF DINT;
    arnCeilingClip : ARRAY[0..319] OF DINT;

    // ---- floors and ceilings
    arnFlatHeight : ARRAY[0..255] OF DINT;
    arnFlatPic : ARRAY[0..255] OF DINT;
    arnFlatBright : ARRAY[0..255] OF DINT;
    arnFlatMin : ARRAY[0..255] OF DINT;
    arnFlatMax : ARRAY[0..255] OF DINT;
    arbTop : ARRAY[0..84295] OF BYTE; // ROW * 257
    arbBottom : ARRAY[0..84295] OF BYTE;
    nFloorFlat : DINT;
    nCeilingFlat : DINT;
    arnSpanStart : ARRAY[0..199] OF DINT;
    arnRowHeight : ARRAY[0..199] OF DINT;
    arnRowDistance : ARRAY[0..199] OF DINT;
    arnRowStepX : ARRAY[0..199] OF DINT;
    arnRowStepY : ARRAY[0..199] OF DINT;
    nPlaneHeight : DINT;
    nPlaneLight : DINT;
    nBaseX : DINT;
    nBaseY : DINT;
    pFlat : POINTER TO BYTE;

    // ---- the wall being drawn
    arWalls : ARRAY[0..255] OF ST_DoomWall;
    nSeg : DINT;
    nSide : DINT;
    nLine : DINT;
    nFront : DINT;
    nBack : DINT; // -1 = nothing behind it
    dwWallAngle1 : DWORD;
    dwNormal : DWORD;
    dwCenterAngle : DWORD;
    nWallDistance : DINT;
    nWallOffset : DINT;
    nScale : DINT;
    nScaleStep : DINT;
    nMidTexture : DINT;
    nTopTexture : DINT;
    nBottomTexture : DINT;
    xMasked : BOOL;
    xTextured : BOOL;
    xMarkFloor : BOOL;
    xMarkCeiling : BOOL;
    nMidTexMid : DINT;
    nTopTexMid : DINT;
    nBottomTexMid : DINT;
    nTopFrac : DINT;
    nTopStep : DINT;
    nBottomFrac : DINT;
    nBottomStep : DINT;
    nPixHigh : DINT;
    nPixHighStep : DINT;
    nPixLow : DINT;
    nPixLowStep : DINT;
    nMaskedClip : DINT;
    nLightRow : DINT;

    // ---- the column being drawn
    dcX : DINT;
    dcYl : DINT;
    dcYh : DINT;
    dcStep : DWORD;
    dcTexMid : DINT;
    dcSource : DINT; // position behind pWad
    dcMap : DINT; // -1 = shadow monster
    nFuzz : DINT;
    arnFuzz : ARRAY[0..49] OF DINT := [320, -320, 320, -320, 320, 320, -320, 320, 320, -320, 320, 320, 320, -320, 320, 320, 320, -320, -320, -320, -320, 320, -320, -320, 320, 320, 320, 320, -320, 320, -320, 320, 320, -320, -320, 320, 320, -320, -320, -320, -320, 320, 320, 320, 320, -320, 320, 320, -320, 320];

    // ---- sprites
    arVisible : ARRAY[0..128] OF ST_DoomVisible;
    arxSorted : ARRAY[0..128] OF BOOL;
    nBottomClip : DINT; // positions in ariClip
    nTopClip : DINT;
    nSpriteScale : DINT;
    nSpriteTop : DINT;
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once, before the first view: a few textures per call
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
END_VAR
VAR
    n : DINT;
    pNumber : POINTER TO DINT;
END_VAR
''', '''pLink := pShared;
pWad := pLink^.pWad;
IF nStep = 0 THEN
    nFree := (pLink^.nWadSize + 15) / 16 * 16 + 16;
    nPatchNames := LumpStart('PNAMES');
    nTexLump1 := LumpStart('TEXTURE1');
    nTexLump2 := LumpStart('TEXTURE2');
    nColorMap := LumpStart('COLORMAP');
    IF (nPatchNames < 0) OR (nTexLump1 < 0) OR (nColorMap < 0) THEN
        RETURN;
    END_IF
    pNumber := ADR(pWad[nTexLump1]);
    nTexture1 := pNumber^;
    nTextures := nTexture1;
    IF nTexLump2 >= 0 THEN
        pNumber := ADR(pWad[nTexLump2]);
        nTextures := nTextures + pNumber^;
    END_IF
    nTextures := MIN(nTextures, MAX_TEXTURES);
    nColumns := 0;
    nStep := 1;
ELSIF nStep <= nTextures THEN
    FOR n := 1 TO 4 DO
        IF nStep <= nTextures THEN
            BuildTexture(nStep - 1);
            nStep := nStep + 1;
        END_IF
    END_FOR
ELSE
    BuildSprites();
    nFirstFlat := LumpNumber('F_START') + 1;
    nFlatLumps := LumpNumber('F_END') - nFirstFlat;
    nLevel := -1;
    nBlocks := -1;
    xReady := TRUE;
END_IF
''', None),
("method", "LumpNumber", '''// ---- number of a lump, -1 = not there
METHOD PRIVATE LumpNumber : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
''', '''LumpNumber := DoomLump(pLink, ADR(sName));
''', "DINT"),
("method", "LumpStart", '''// ---- where a lump starts in the WAD, -1 = not there
METHOD PRIVATE LumpStart : DINT
VAR_INPUT
    sName : STRING(8);
END_VAR
VAR
    n : DINT;
END_VAR
''', '''n := DoomLump(pLink, ADR(sName));
IF n < 0 THEN
    LumpStart := -1;
ELSE
    LumpStart := Position(n);
END_IF
''', "DINT"),
("method", "Position", '''// ---- where lump n starts in the WAD
METHOD PRIVATE Position : DINT
VAR_INPUT
    n : DINT;
END_VAR
VAR
    pNumber : POINTER TO DINT;
END_VAR
''', '''pNumber := ADR(pWad[pLink^.nLumpTable + n * 16]);
Position := pNumber^;
''', "DINT"),
("method", "BuildTexture", '''// ---- find the pixels of every column of a texture. Columns made of several
// patches are put together behind the WAD.
METHOD PRIVATE BuildTexture
VAR_INPUT
    nTexture : DINT;
END_VAR
VAR
    pNumber : POINTER TO DINT;
    pTex : POINTER TO INT;
    pPatch : POINTER TO INT;
    pLumpName : POINTER TO BYTE;
    pOffset : POINTER TO DINT;
    pPost : POINTER TO BYTE;
    nTexWidth : DINT;
    nTexHeight : DINT;
    nPatches : DINT;
    nPart : DINT;
    nPass : DINT;
    nX1 : DINT;
    nX2 : DINT;
    x : DINT;
    y : DINT;
    nPatch : DINT;
    nCount : DINT;
    nStart : DINT;
    nFrom : DINT;
    nTo : DINT;
    nFirst : DINT;
    arName : ARRAY[0..8] OF BYTE;
END_VAR
''', '''IF nTexture < nTexture1 THEN
    pNumber := ADR(pWad[nTexLump1 + 4 + nTexture * 4]);
    pTex := ADR(pWad[nTexLump1 + pNumber^]);
ELSE
    pNumber := ADR(pWad[nTexLump2 + 4 + (nTexture - nTexture1) * 4]);
    pTex := ADR(pWad[nTexLump2 + pNumber^]);
END_IF
nTexWidth := INT_TO_DINT(pTex[6]);
nTexHeight := INT_TO_DINT(pTex[7]);
nPatches := INT_TO_DINT(pTex[10]);
nFirst := nColumns;
IF (nTexWidth < 1) OR (nTexWidth > 1024) OR (nFirst + nTexWidth > MAX_COLUMNS) THEN
    RETURN;
END_IF
nColumns := nColumns + nTexWidth;
arnTexFirst[nTexture] := nFirst;
arnTexHeight[nTexture] := nTexHeight * 65536;
x := 1;
WHILE x * 2 <= nTexWidth DO
    x := x * 2;
END_WHILE
arnTexMask[nTexture] := x - 1;
FOR x := 0 TO nTexWidth - 1 DO
    arbCount[x] := 0;
    arnColumn[nFirst + x] := nColorMap; // something harmless
END_FOR

// First look which columns have more than one patch, then draw those
FOR nPass := 1 TO 2 DO
    FOR nPart := 0 TO nPatches - 1 DO
        nX1 := INT_TO_DINT(pTex[11 + nPart * 5]);
        nStart := INT_TO_DINT(pTex[12 + nPart * 5]);
        nPatch := INT_TO_DINT(pTex[13 + nPart * 5]);
        pLumpName := ADR(pWad[nPatchNames + 4 + nPatch * 8]);
        FOR x := 0 TO 7 DO
            arName[x] := pLumpName[x];
            IF (arName[x] >= 97) AND (arName[x] <= 122) THEN
                arName[x] := arName[x] - 32;
            END_IF
        END_FOR
        nPatch := DoomLump(pLink, ADR(arName));
        IF nPatch >= 0 THEN
            nPatch := Position(nPatch);
            pPatch := ADR(pWad[nPatch]);
            pOffset := ADR(pWad[nPatch + 8]);
            nX2 := MIN(nX1 + INT_TO_DINT(pPatch[0]), nTexWidth);
            FOR x := MAX(nX1, 0) TO nX2 - 1 DO
                IF nPass = 1 THEN
                    IF arbCount[x] < 255 THEN
                        arbCount[x] := arbCount[x] + 1;
                    END_IF
                    arnColumn[nFirst + x] := nPatch + pOffset[x - nX1] + 3;
                ELSIF arbCount[x] > 1 THEN
                    pPost := ADR(pWad[nPatch + pOffset[x - nX1]]);
                    WHILE pPost[0] <> 255 DO
                        nCount := BYTE_TO_DINT(pPost[1]);
                        nTo := nStart + BYTE_TO_DINT(pPost[0]);
                        FOR y := 0 TO nCount - 1 DO
                            IF (nTo + y >= 0) AND (nTo + y < nTexHeight) THEN
                                nFrom := arnColumn[nFirst + x] + nTo + y;
                                pWad[nFrom] := pPost[3 + y];
                            END_IF
                        END_FOR
                        pPost := ADR(pPost[nCount + 4]);
                    END_WHILE
                END_IF
            END_FOR
        END_IF
    END_FOR
    IF nPass = 1 THEN
        FOR x := 0 TO nTexWidth - 1 DO
            IF (arbCount[x] > 1) AND (nFree + nTexHeight + 256 < pLink^.nWadMax) THEN
                arnColumn[nFirst + x] := nFree;
                nFree := nFree + nTexHeight;
            ELSIF arbCount[x] > 1 THEN
                arbCount[x] := 1; // no room
            END_IF
        END_FOR
    END_IF
END_FOR
''', None),
("method", "BuildSprites", '''// ---- sprites are found by name: 4 letters, frame, rotation, and maybe a
// second frame and rotation that shows the same patch mirrored
METHOD PRIVATE BuildSprites
VAR
    nLump : DINT;
    nFirst : DINT;
    nLast : DINT;
    n : DINT;
    pName : POINTER TO BYTE;
    pWant : POINTER TO BYTE;
END_VAR
''', '''nFirst := LumpNumber('S_START') + 1;
nLast := LumpNumber('S_END') - 1;
FOR nLump := nFirst TO nLast DO
    pName := ADR(pWad[pLink^.nLumpTable + nLump * 16 + 8]);
    FOR n := 0 TO MIN(pLink^.nSprites, MAX_SPRITES) - 1 DO
        pWant := ADR(pLink^.pSpriteNames[n * 4]);
        IF (pName[0] = pWant[0]) AND (pName[1] = pWant[1]) AND (pName[2] = pWant[2]) AND (pName[3] = pWant[3]) THEN
            AddSprite(n, nLump, BYTE_TO_DINT(pName[4]) - 65, BYTE_TO_DINT(pName[5]) - 48, FALSE);
            IF pName[6] <> 0 THEN
                AddSprite(n, nLump, BYTE_TO_DINT(pName[6]) - 65, BYTE_TO_DINT(pName[7]) - 48, TRUE);
            END_IF
        END_IF
    END_FOR
END_FOR
''', None),
("method", "AddSprite", '''// ---- one picture of a sprite
METHOD PRIVATE AddSprite
VAR_INPUT
    nSprite : DINT;
    nLump : DINT;
    nFrame : DINT;
    nTurn : DINT; // 0 = from all sides, 1..8 = one side
    xMirror : BOOL;
END_VAR
VAR
    j : DINT;
    nAt : DINT;
END_VAR
''', '''IF (nFrame < 0) OR (nFrame > 31) OR (nTurn < 0) OR (nTurn > 8) THEN
    RETURN;
END_IF
nAt := (nSprite * 32 + nFrame) * 8;
IF nTurn = 0 THEN
    arxSprTurns[nAt / 8] := FALSE;
    FOR j := 0 TO 7 DO
        arnSprFrame[nAt + j] := Position(nLump);
        arxSprMirror[nAt + j] := xMirror;
    END_FOR
ELSE
    arxSprTurns[nAt / 8] := TRUE;
    arnSprFrame[nAt + nTurn - 1] := Position(nLump);
    arxSprMirror[nAt + nTurn - 1] := xMirror;
END_IF
''', None),
("method", "LoadLevel", '''// ---- a new level started: find its lumps
METHOD PRIVATE LoadLevel
VAR
    nMap : DINT;
    pSize : POINTER TO DINT;
END_VAR
''', '''nMap := DoomLump(pLink, ADR(pLink^.arMapName));
IF nMap < 0 THEN
    RETURN;
END_IF
pLines := ADR(pWad[Position(nMap + 2)]);
pVertex := ADR(pWad[Position(nMap + 4)]);
pSegs := ADR(pWad[Position(nMap + 5)]);
pSubs := ADR(pWad[Position(nMap + 6)]);
pNodes := ADR(pWad[Position(nMap + 7)]);
pSize := ADR(pWad[pLink^.nLumpTable + (nMap + 7) * 16 + 4]);
nNodes := pSize^ / 28;
nLevel := pLink^.nLevel;
''', None),
("method", "SetSize", '''// ---- the size of the view changed: calculate the tables again. This takes a
// while, so do it in a cycle of its own. FALSE = there was nothing to do
METHOD SetSize : BOOL
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
END_VAR
VAR
    i : DINT;
    j : DINT;
    n : DINT;
    nFocal : DINT;
    nFar : DINT;
    nShownWidth : DINT;
    nTop : DINT;
END_VAR
''', '''pLink := pShared;
SetSize := (nBlocks <> pLink^.nBlocks) OR (nDetail <> pLink^.nDetail);
IF NOT SetSize THEN
    RETURN;
END_IF
pTangent := pLink^.pTangent;
pSine := pLink^.pSine;
nBlocks := pLink^.nBlocks;
nDetail := pLink^.nDetail;
IF nBlocks >= 11 THEN
    nShownWidth := 320;
    nHeight := 200;
    nTop := 0;
ELSE
    nShownWidth := nBlocks * 32;
    nHeight := nBlocks * 168 / 10 / 8 * 8;
    nTop := 0;
    IF nShownWidth < 320 THEN
        nTop := (168 - nHeight) / 2;
    END_IF
END_IF
nWidth := nShownWidth;
IF nDetail = 1 THEN
    nWidth := nShownWidth / 2;
END_IF
pFirst := ADR(pLink^.pScreen[nTop * 320 + (320 - nShownWidth) / 2]);
nCenterY := nHeight / 2;
nCenterX := nWidth / 2;
nCenterXFrac := nCenterX * 65536;
nCenterYFrac := nCenterY * 65536;
nWeaponScale := 65536 * nWidth / 320;
nWeaponStep := DINT#20971520 / nWidth; // 320 * 65536

// Which screen column belongs to which angle, and back
nFocal := DoomDiv(nCenterXFrac, pTangent[3072]);
FOR i := 0 TO 4095 DO
    IF pTangent[i] > 131072 THEN
        n := -1;
    ELSIF pTangent[i] < -131072 THEN
        n := nWidth + 1;
    ELSE
        n := DoomMul(pTangent[i], nFocal);
        n := DoomShr(nCenterXFrac - n + 65535, 16);
        n := LIMIT(-1, n, nWidth + 1);
    END_IF
    arnAngleToX[i] := n;
END_FOR
i := 0;
FOR j := nWidth TO 0 BY -1 DO
    WHILE arnAngleToX[i] > j DO
        i := i + 1;
    END_WHILE
    ardwXToAngle[j] := SHL(DINT_TO_DWORD(i), 19);
    ardwXToAngle[j] := ardwXToAngle[j] - ANG90;
END_FOR
FOR i := 0 TO 4095 DO
    arnAngleToX[i] := LIMIT(0, arnAngleToX[i], nWidth);
END_FOR
dwClipAngle := ardwXToAngle[0];
dwClipTwice := dwClipAngle * 2;

FOR i := 0 TO 319 DO
    ariClip[CLIP_NONE + i] := -1;
    ariClip[CLIP_HEIGHT + i] := DINT_TO_INT(nHeight);
END_FOR
FOR i := 0 TO nHeight - 1 DO
    n := ABS((i - nHeight / 2) * 65536 + 32768);
    arnRowSlope[i] := DoomDiv(nShownWidth / 2 * 65536, n);
END_FOR
FOR i := 0 TO nWidth - 1 DO
    n := ABS(pSine[DWORD_TO_DINT(SHR(ardwXToAngle[i], 19)) + 2048]);
    arnDistScale[i] := DoomDiv(65536, n);
END_FOR

// Farther away is darker
FOR j := 0 TO 127 DO
    nFar := DoomDiv(10485760, (j + 1) * 1048576) / 4096 / 2;
    FOR i := 0 TO 15 DO
        n := LIMIT(0, (15 - i) * 4 - nFar, 31);
        arnFlatLight[i * 128 + j] := nColorMap + n * 256;
    END_FOR
END_FOR
FOR j := 0 TO 47 DO
    nFar := j * 320 / nShownWidth / 2;
    FOR i := 0 TO 15 DO
        n := LIMIT(0, (15 - i) * 4 - nFar, 31);
        arnWallLight[i * 48 + j] := nColorMap + n * 256;
    END_FOR
END_FOR
''', "BOOL"),
("method", "SpritePatch", '''// ---- the patch of a sprite seen from the front, -1 = none
METHOD SpritePatch : DINT
VAR_INPUT
    nSprite : DINT;
    nFrame : DINT;
END_VAR
''', '''SpritePatch := -1;
IF (nSprite >= 0) AND (nSprite < MAX_SPRITES) THEN
    SpritePatch := arnSprFrame[(nSprite * 32 + nFrame) * 8];
    IF SpritePatch = 0 THEN
        SpritePatch := -1;
    END_IF
END_IF
''', "DINT"),
("method", "SpriteMirrored", '''METHOD SpriteMirrored : BOOL
VAR_INPUT
    nSprite : DINT;
    nFrame : DINT;
END_VAR
''', '''SpriteMirrored := arxSprMirror[(nSprite * 32 + nFrame) * 8];
''', "BOOL"),
("method", "DrawView", '''// ---- draw one complete 3D view. SetSize must have been called
METHOD DrawView
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
END_VAR
VAR
    i : DINT;
    n : DINT;
END_VAR
''', '''pLink := pShared;
pWad := pLink^.pWad;
pSine := pLink^.pSine;
pTangent := pLink^.pTangent;
pArcTan := pLink^.pArcTan;
pSectors := pLink^.pSectors;
pSides := pLink^.pSides;
IF nLevel <> pLink^.nLevel THEN
    LoadLevel();
    IF nLevel <> pLink^.nLevel THEN
        RETURN;
    END_IF
END_IF

nViewX := pLink^.nViewX;
nViewY := pLink^.nViewY;
nViewZ := pLink^.nViewZ;
dwViewAngle := pLink^.dwViewAngle;
n := DWORD_TO_DINT(SHR(dwViewAngle, 19));
nViewSin := pSine[n];
nViewCos := pSine[n + 2048];
nExtraLight := pLink^.nExtraLight;
nFixed := 0;
IF pLink^.nFixedMap > 0 THEN
    nFixed := nColorMap + pLink^.nFixedMap * 256;
END_IF
nSkyFlat := pLink^.nSkyFlat;

// Everything is open, nothing is drawn
nWalls := 0;
nFlats := 0;
nShown := 0;
nClip := CLIP_FREE;
nSolid := 2;
arnSolidFirst[0] := -2147483647;
arnSolidLast[0] := -1;
arnSolidFirst[1] := nWidth;
arnSolidLast[1] := 2147483647;
FOR i := 0 TO nWidth - 1 DO
    arnFloorClip[i] := nHeight;
    arnCeilingClip[i] := -1;
END_FOR
FOR i := 0 TO nHeight - 1 DO
    arnRowHeight[i] := 0;
END_FOR
FOR i := 0 TO MIN(pLink^.nSectors, 8192) - 1 DO
    arxSectorDone[i] := FALSE;
END_FOR
n := DWORD_TO_DINT(SHR(dwViewAngle, 19));
n := (n + 6144) MOD 8192;
nBaseX := DoomDiv(pSine[n + 2048], nCenterXFrac);
nBaseY := -DoomDiv(pSine[n], nCenterXFrac);

WalkLevel();
DrawFlats();
DrawSprites();
''', None),
("method", "WalkLevel", '''// ---- go through the level from near to far
METHOD PRIVATE WalkLevel
VAR
    nDepth : DINT;
    n : DINT;
    nNear : DINT;
    pNode : POINTER TO ST_MapNode;
END_VAR
''', '''IF nNodes = 0 THEN
    DrawSubsector(0);
    RETURN;
END_IF
n := nNodes - 1;
nDepth := 0;
WHILE TRUE DO
    // Down along the near side, remember the far sides
    WHILE n < 32768 DO
        pNode := ADR(pNodes[n]);
        nNear := PointSide(INT_TO_DINT(pNode^.iX) * 65536, INT_TO_DINT(pNode^.iY) * 65536, INT_TO_DINT(pNode^.iDx) * 65536, INT_TO_DINT(pNode^.iDy) * 65536, nViewX, nViewY);
        IF nDepth < 512 THEN
            arnStack[nDepth] := n * 2 + 1 - nNear;
            nDepth := nDepth + 1;
        END_IF
        n := WORD_TO_DINT(pNode^.arChild[nNear]);
    END_WHILE
    DrawSubsector(n - 32768);
    // Back up to the first far side that can be seen
    n := -1;
    WHILE (nDepth > 0) AND (n < 0) DO
        nDepth := nDepth - 1;
        pNode := ADR(pNodes[arnStack[nDepth] / 2]);
        IF BoxVisible(pNode, arnStack[nDepth] MOD 2) THEN
            n := WORD_TO_DINT(pNode^.arChild[arnStack[nDepth] MOD 2]);
        END_IF
    END_WHILE
    IF n < 0 THEN
        EXIT;
    END_IF
END_WHILE
''', None),
("method", "PointSide", '''// ---- on which side of a line is a point? 0 = front, 1 = back
METHOD PRIVATE PointSide : DINT
VAR_INPUT
    nLineX : DINT;
    nLineY : DINT;
    nLineDx : DINT;
    nLineDy : DINT;
    nX : DINT;
    nY : DINT;
END_VAR
VAR
    nDx : DINT;
    nDy : DINT;
    xBack : BOOL;
END_VAR
''', '''IF nLineDx = 0 THEN
    IF nX <= nLineX THEN
        xBack := nLineDy > 0;
    ELSE
        xBack := nLineDy < 0;
    END_IF
ELSIF nLineDy = 0 THEN
    IF nY <= nLineY THEN
        xBack := nLineDx < 0;
    ELSE
        xBack := nLineDx > 0;
    END_IF
ELSE
    nDx := nX - nLineX;
    nDy := nY - nLineY;
    IF ((nLineDy < 0) XOR (nLineDx < 0)) XOR ((nDx < 0) XOR (nDy < 0)) THEN
        xBack := (nLineDy < 0) XOR (nDx < 0);
    ELSE
        xBack := DoomMul(nDy, DoomShr(nLineDx, 16)) >= DoomMul(DoomShr(nLineDy, 16), nDx);
    END_IF
END_IF
IF xBack THEN
    PointSide := 1;
ELSE
    PointSide := 0;
END_IF
''', "DINT"),
("method", "PointAngle", '''// ---- direction from the player to a point
METHOD PRIVATE PointAngle : DWORD
VAR_INPUT
    nX : DINT;
    nY : DINT;
END_VAR
VAR
    nDx : DINT;
    nDy : DINT;
END_VAR
''', '''nDx := nX - nViewX;
nDy := nY - nViewY;
PointAngle := DoomAngle(pArcTan, nDx, nDy);
''', "DWORD"),
("method", "BoxVisible", '''// ---- can a part of the level be seen between the walls drawn so far?
METHOD PRIVATE BoxVisible : BOOL
VAR_INPUT
    pNode : POINTER TO ST_MapNode;
    nChild : DINT;
END_VAR
VAR
    nTop : DINT;
    nBottom : DINT;
    nLeft : DINT;
    nRight : DINT;
    nX1 : DINT;
    nY1 : DINT;
    nX2 : DINT;
    nY2 : DINT;
    nPlace : DINT;
    dw1 : DWORD;
    dw2 : DWORD;
    dwSpan : DWORD;
    dwPart : DWORD;
    i : DINT;
END_VAR
''', '''nTop := INT_TO_DINT(pNode^.arBox[nChild * 4]) * 65536;
nBottom := INT_TO_DINT(pNode^.arBox[nChild * 4 + 1]) * 65536;
nLeft := INT_TO_DINT(pNode^.arBox[nChild * 4 + 2]) * 65536;
nRight := INT_TO_DINT(pNode^.arBox[nChild * 4 + 3]) * 65536;
IF nViewX <= nLeft THEN
    nPlace := 0;
ELSIF nViewX < nRight THEN
    nPlace := 1;
ELSE
    nPlace := 2;
END_IF
IF nViewY < nTop THEN
    IF nViewY > nBottom THEN
        nPlace := nPlace + 3;
    ELSE
        nPlace := nPlace + 6;
    END_IF
END_IF

// The two corners that are the edges as seen from here
CASE nPlace OF
    0:
        nX1 := nRight; nY1 := nTop; nX2 := nLeft; nY2 := nBottom;
    1:
        nX1 := nRight; nY1 := nTop; nX2 := nLeft; nY2 := nTop;
    2:
        nX1 := nRight; nY1 := nBottom; nX2 := nLeft; nY2 := nTop;
    3:
        nX1 := nLeft; nY1 := nTop; nX2 := nLeft; nY2 := nBottom;
    5:
        nX1 := nRight; nY1 := nBottom; nX2 := nRight; nY2 := nTop;
    6:
        nX1 := nLeft; nY1 := nTop; nX2 := nRight; nY2 := nBottom;
    7:
        nX1 := nLeft; nY1 := nBottom; nX2 := nRight; nY2 := nBottom;
    8:
        nX1 := nLeft; nY1 := nBottom; nX2 := nRight; nY2 := nTop;
ELSE
    BoxVisible := TRUE; // the player is in it
    RETURN;
END_CASE
dw1 := PointAngle(nX1, nY1);
dw1 := dw1 - dwViewAngle;
dw2 := PointAngle(nX2, nY2);
dw2 := dw2 - dwViewAngle;
dwSpan := dw1 - dw2;
IF dwSpan >= ANG180 THEN
    BoxVisible := TRUE;
    RETURN;
END_IF
BoxVisible := FALSE;
dwPart := dw1 + dwClipAngle;
IF dwPart > dwClipTwice THEN
    dwPart := dwPart - dwClipTwice;
    IF dwPart >= dwSpan THEN
        RETURN;
    END_IF
    dw1 := dwClipAngle;
END_IF
dwPart := dwClipAngle - dw2;
IF dwPart > dwClipTwice THEN
    dwPart := dwPart - dwClipTwice;
    IF dwPart >= dwSpan THEN
        RETURN;
    END_IF
    dw2 := 0 - dwClipAngle;
END_IF
dw1 := dw1 + ANG90;
dw2 := dw2 + ANG90;
nX1 := arnAngleToX[DWORD_TO_DINT(SHR(dw1, 19))];
nX2 := arnAngleToX[DWORD_TO_DINT(SHR(dw2, 19))];
IF nX1 = nX2 THEN
    RETURN;
END_IF
nX2 := nX2 - 1;
i := 0;
WHILE arnSolidLast[i] < nX2 DO
    i := i + 1;
END_WHILE
BoxVisible := (nX1 < arnSolidFirst[i]) OR (nX2 > arnSolidLast[i]);
''', "BOOL"),
("method", "DrawSubsector", '''// ---- a piece of floor with its walls and things
METHOD PRIVATE DrawSubsector
VAR_INPUT
    nSub : DINT;
END_VAR
VAR
    i : DINT;
    nCount : DINT;
    nFirst : DINT;
    pSeg : POINTER TO ST_MapSeg;
    pLine : POINTER TO ST_MapLine;
END_VAR
''', '''nCount := WORD_TO_DINT(pSubs[nSub * 2]);
nFirst := WORD_TO_DINT(pSubs[nSub * 2 + 1]);
pSeg := ADR(pSegs[nFirst]);
pLine := ADR(pLines[WORD_TO_DINT(pSeg^.wLine)]);
nFront := pSides[WORD_TO_DINT(pLine^.arSide[WORD_TO_DINT(pSeg^.wSide)])].nSector;

nFloorFlat := -1;
IF pSectors[nFront].nFloor < nViewZ THEN
    nFloorFlat := FindFlat(pSectors[nFront].nFloor, pSectors[nFront].nFloorPic, pSectors[nFront].nLight);
END_IF
nCeilingFlat := -1;
IF (pSectors[nFront].nCeiling > nViewZ) OR (pSectors[nFront].nCeilingPic = nSkyFlat) THEN
    nCeilingFlat := FindFlat(pSectors[nFront].nCeiling, pSectors[nFront].nCeilingPic, pSectors[nFront].nLight);
END_IF
AddThings();
FOR i := nFirst TO nFirst + nCount - 1 DO
    AddSeg(i);
END_FOR
''', None),
("method", "FindFlat", '''// ---- look for a floor or ceiling with the same looks, or start a new one
METHOD PRIVATE FindFlat : DINT
VAR_INPUT
    nLevelHeight : DINT;
    nPic : DINT;
    nBright : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''IF nPic = nSkyFlat THEN
    nLevelHeight := 0; // all sky is one
    nBright := 0;
END_IF
FOR i := 0 TO nFlats - 1 DO
    IF (arnFlatHeight[i] = nLevelHeight) AND (arnFlatPic[i] = nPic) AND (arnFlatBright[i] = nBright) THEN
        FindFlat := i;
        RETURN;
    END_IF
END_FOR
FindFlat := NewFlat(nLevelHeight, nPic, nBright, 320, -1);
''', "DINT"),
("method", "NewFlat", '''// ---- start a new floor or ceiling
METHOD PRIVATE NewFlat : DINT
VAR_INPUT
    nLevelHeight : DINT;
    nPic : DINT;
    nBright : DINT;
    nFirst : DINT;
    nLast : DINT;
END_VAR
VAR
    i : DINT;
    pFill : POINTER TO LWORD;
END_VAR
''', '''IF nFlats >= MAX_FLATS THEN
    nFlats := MAX_FLATS - 1; // very complex view: the last one is lost
END_IF
arnFlatHeight[nFlats] := nLevelHeight;
arnFlatPic[nFlats] := nPic;
arnFlatBright[nFlats] := nBright;
arnFlatMin[nFlats] := nFirst;
arnFlatMax[nFlats] := nLast;
pFill := ADR(arbTop[nFlats * ROW]);
FOR i := 0 TO 40 DO
    pFill[i] := 16#FFFFFFFFFFFFFFFF; // 255 = nothing in this column
END_FOR
NewFlat := nFlats;
nFlats := nFlats + 1;
''', "DINT"),
("method", "CheckFlat", '''// ---- may a wall mark these columns of a floor? If they are taken: a new one
METHOD PRIVATE CheckFlat : DINT
VAR_INPUT
    nFlat : DINT;
    nFirst : DINT;
    nLast : DINT;
END_VAR
VAR
    nLow : DINT;
    nHigh : DINT;
    x : DINT;
    nAt : DINT;
END_VAR
''', '''nLow := MAX(nFirst, arnFlatMin[nFlat]);
nHigh := MIN(nLast, arnFlatMax[nFlat]);
nAt := nFlat * ROW + 1;
x := nLow;
WHILE x <= nHigh DO
    IF arbTop[nAt + x] <> 255 THEN
        CheckFlat := NewFlat(arnFlatHeight[nFlat], arnFlatPic[nFlat], arnFlatBright[nFlat], nFirst, nLast);
        RETURN;
    END_IF
    x := x + 1;
END_WHILE
arnFlatMin[nFlat] := MIN(nFirst, arnFlatMin[nFlat]);
arnFlatMax[nFlat] := MAX(nLast, arnFlatMax[nFlat]);
CheckFlat := nFlat;
''', "DINT"),
("method", "AddSeg", '''// ---- a piece of wall: which screen columns, and does it hide what is behind?
METHOD PRIVATE AddSeg
VAR_INPUT
    nNumber : DINT;
END_VAR
VAR
    pSeg : POINTER TO ST_MapSeg;
    pLine : POINTER TO ST_MapLine;
    n1 : DINT;
    n2 : DINT;
    dw1 : DWORD;
    dw2 : DWORD;
    dwSpan : DWORD;
    dwPart : DWORD;
END_VAR
''', '''pSeg := ADR(pSegs[nNumber]);
n1 := WORD_TO_DINT(pSeg^.wVertex1) * 2;
n2 := WORD_TO_DINT(pSeg^.wVertex2) * 2;
dw1 := PointAngle(INT_TO_DINT(pVertex[n1]) * 65536, INT_TO_DINT(pVertex[n1 + 1]) * 65536);
dw2 := PointAngle(INT_TO_DINT(pVertex[n2]) * 65536, INT_TO_DINT(pVertex[n2 + 1]) * 65536);
dwSpan := dw1 - dw2;
IF dwSpan >= ANG180 THEN
    RETURN; // seen from behind
END_IF
dwWallAngle1 := dw1;
dw1 := dw1 - dwViewAngle;
dw2 := dw2 - dwViewAngle;
dwPart := dw1 + dwClipAngle;
IF dwPart > dwClipTwice THEN
    dwPart := dwPart - dwClipTwice;
    IF dwPart >= dwSpan THEN
        RETURN;
    END_IF
    dw1 := dwClipAngle;
END_IF
dwPart := dwClipAngle - dw2;
IF dwPart > dwClipTwice THEN
    dwPart := dwPart - dwClipTwice;
    IF dwPart >= dwSpan THEN
        RETURN;
    END_IF
    dw2 := 0 - dwClipAngle;
END_IF
dw1 := dw1 + ANG90;
dw2 := dw2 + ANG90;
n1 := arnAngleToX[DWORD_TO_DINT(SHR(dw1, 19))];
n2 := arnAngleToX[DWORD_TO_DINT(SHR(dw2, 19))];
IF n1 = n2 THEN
    RETURN;
END_IF

nSeg := nNumber;
nLine := WORD_TO_DINT(pSeg^.wLine);
pLine := ADR(pLines[nLine]);
nSide := WORD_TO_DINT(pLine^.arSide[WORD_TO_DINT(pSeg^.wSide)]);
nBack := BackSector(pSeg, pLine);
IF nBack < 0 THEN
    ClipSolid(n1, n2 - 1);
ELSIF (pSectors[nBack].nCeiling <= pSectors[nFront].nFloor) OR (pSectors[nBack].nFloor >= pSectors[nFront].nCeiling) THEN
    ClipSolid(n1, n2 - 1); // a closed door
ELSIF (pSectors[nBack].nCeiling <> pSectors[nFront].nCeiling) OR (pSectors[nBack].nFloor <> pSectors[nFront].nFloor) THEN
    ClipPass(n1, n2 - 1); // a window or step
ELSIF (pSectors[nBack].nCeilingPic <> pSectors[nFront].nCeilingPic) OR (pSectors[nBack].nFloorPic <> pSectors[nFront].nFloorPic) OR (pSectors[nBack].nLight <> pSectors[nFront].nLight) OR (pSides[nSide].nMiddle <> 0) THEN
    ClipPass(n1, n2 - 1);
END_IF
''', None),
("method", "BackSector", '''// ---- the sector behind a wall piece, -1 = none
METHOD PRIVATE BackSector : DINT
VAR_INPUT
    pSeg : POINTER TO ST_MapSeg;
    pLine : POINTER TO ST_MapLine;
END_VAR
VAR
    n : DINT;
END_VAR
''', '''BackSector := -1;
IF (pLine^.wFlags AND 4) <> 0 THEN
    n := WORD_TO_DINT(pLine^.arSide[1 - WORD_TO_DINT(pSeg^.wSide)]);
    IF n < pLink^.nSides THEN
        BackSector := pSides[n].nSector;
    END_IF
END_IF
''', "DINT"),
("method", "ClipSolid", '''// ---- draw the parts of a solid wall that are still open, then close them
METHOD PRIVATE ClipSolid
VAR_INPUT
    nFirst : DINT;
    nLast : DINT;
END_VAR
VAR
    i : DINT;
    j : DINT;
    xEnd : BOOL;
    xInside : BOOL;
END_VAR
''', '''i := 0;
WHILE arnSolidLast[i] < nFirst - 1 DO
    i := i + 1;
END_WHILE
IF nFirst < arnSolidFirst[i] THEN
    IF nLast < arnSolidFirst[i] - 1 THEN
        // Completely open: put it in between
        DrawWall(nFirst, nLast);
        IF nSolid < 127 THEN
            FOR j := nSolid TO i + 1 BY -1 DO
                arnSolidFirst[j] := arnSolidFirst[j - 1];
                arnSolidLast[j] := arnSolidLast[j - 1];
            END_FOR
            nSolid := nSolid + 1;
            arnSolidFirst[i] := nFirst;
            arnSolidLast[i] := nLast;
        END_IF
        RETURN;
    END_IF
    DrawWall(nFirst, arnSolidFirst[i] - 1);
    arnSolidFirst[i] := nFirst;
END_IF
IF nLast <= arnSolidLast[i] THEN
    RETURN;
END_IF
j := i;
xInside := FALSE;
WHILE nLast >= arnSolidFirst[j + 1] - 1 DO
    DrawWall(arnSolidLast[j] + 1, arnSolidFirst[j + 1] - 1);
    j := j + 1;
    IF nLast <= arnSolidLast[j] THEN
        arnSolidLast[i] := arnSolidLast[j];
        xInside := TRUE;
        EXIT;
    END_IF
END_WHILE
IF NOT xInside THEN
    DrawWall(arnSolidLast[j] + 1, nLast);
    arnSolidLast[i] := nLast;
END_IF
IF j = i THEN
    RETURN;
END_IF
// Remove the parts that are now one with part i
WHILE TRUE DO
    xEnd := j = nSolid;
    j := j + 1;
    IF xEnd THEN
        EXIT;
    END_IF
    i := i + 1;
    arnSolidFirst[i] := arnSolidFirst[j];
    arnSolidLast[i] := arnSolidLast[j];
END_WHILE
nSolid := i + 1;
''', None),
("method", "ClipPass", '''// ---- draw the open parts of a wall you can look past
METHOD PRIVATE ClipPass
VAR_INPUT
    nFirst : DINT;
    nLast : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''i := 0;
WHILE arnSolidLast[i] < nFirst - 1 DO
    i := i + 1;
END_WHILE
IF nFirst < arnSolidFirst[i] THEN
    IF nLast < arnSolidFirst[i] - 1 THEN
        DrawWall(nFirst, nLast);
        RETURN;
    END_IF
    DrawWall(nFirst, arnSolidFirst[i] - 1);
END_IF
IF nLast <= arnSolidLast[i] THEN
    RETURN;
END_IF
WHILE nLast >= arnSolidFirst[i + 1] - 1 DO
    DrawWall(arnSolidLast[i] + 1, arnSolidFirst[i + 1] - 1);
    i := i + 1;
    IF nLast <= arnSolidLast[i] THEN
        RETURN;
    END_IF
END_WHILE
DrawWall(arnSolidLast[i] + 1, nLast);
''', None),
("method", "ScaleAt", '''// ---- how big is the wall at this angle?
METHOD PRIVATE ScaleAt : DINT
VAR_INPUT
    dwAngle : DWORD;
END_VAR
VAR
    dwA : DWORD;
    dwB : DWORD;
    nNum : DINT;
    nDen : DINT;
END_VAR
''', '''dwA := ANG90 + dwAngle - dwViewAngle;
dwB := ANG90 + dwAngle - dwNormal;
nNum := DoomMul(nCenterXFrac, pSine[DWORD_TO_DINT(SHR(dwB, 19))]);
IF nDetail = 1 THEN
    nNum := nNum * 2;
END_IF
nDen := DoomMul(nWallDistance, pSine[DWORD_TO_DINT(SHR(dwA, 19))]);
IF nDen > DoomShr(nNum, 16) THEN
    ScaleAt := LIMIT(256, DoomDiv(nNum, nDen), 4194304);
ELSE
    ScaleAt := 4194304;
END_IF
''', "DINT"),
("method", "WallLight", '''// ---- first entry in arnWallLight for a wall; walls north-south and east-west
// differ a little, that makes corners visible
METHOD PRIVATE WallLight : DINT
VAR_INPUT
    pSeg : POINTER TO ST_MapSeg;
    nSector : DINT;
END_VAR
VAR
    n : DINT;
    n1 : DINT;
    n2 : DINT;
END_VAR
''', '''n := DoomShr(pSectors[nSector].nLight, 4) + nExtraLight;
n1 := WORD_TO_DINT(pSeg^.wVertex1) * 2;
n2 := WORD_TO_DINT(pSeg^.wVertex2) * 2;
IF pVertex[n1 + 1] = pVertex[n2 + 1] THEN
    n := n - 1;
ELSIF pVertex[n1] = pVertex[n2] THEN
    n := n + 1;
END_IF
WallLight := LIMIT(0, n, 15) * 48;
''', "DINT"),
("method", "DrawWall", '''// ---- prepare and draw columns nStart..nStop of the wall
METHOD PRIVATE DrawWall
VAR_INPUT
    nStart : DINT;
    nStop : DINT;
END_VAR
VAR
    pSeg : POINTER TO ST_MapSeg;
    pLine : POINTER TO ST_MapLine;
    wFlags : WORD;
    dwOffset : DWORD;
    dwTurn : DWORD;
    n : DINT;
    x : DINT;
    nHyp : DINT;
    nDx : DINT;
    nDy : DINT;
    nTop : DINT;
    nBottom : DINT;
    nHigh : DINT;
    nLow : DINT;
    nFloor : DINT;
    nCeiling : DINT;
    nBackFloor : DINT;
    nBackCeiling : DINT;
    nCenter : DINT;
END_VAR
''', '''IF nWalls >= MAX_WALLS THEN
    RETURN;
END_IF
pSeg := ADR(pSegs[nSeg]);
pLine := ADR(pLines[nLine]);
wFlags := pLine^.wFlags;
pLink^.pLineInfo[nLine] := pLink^.pLineInfo[nLine] OR 1;

// Distance to the wall, measured square to it
dwNormal := SHL(WORD_TO_DWORD(pSeg^.wAngle), 16);
dwNormal := dwNormal + ANG90;
dwOffset := dwNormal - dwWallAngle1;
IF dwOffset > ANG180 THEN
    dwOffset := 0 - dwOffset;
END_IF
IF dwOffset > ANG90 THEN
    dwOffset := ANG90;
END_IF
n := WORD_TO_DINT(pSeg^.wVertex1) * 2;
nDx := INT_TO_DINT(pVertex[n]) * 65536 - nViewX;
nDx := ABS(nDx);
nDy := INT_TO_DINT(pVertex[n + 1]) * 65536 - nViewY;
nDy := ABS(nDy);
IF nDy > nDx THEN
    n := nDx;
    nDx := nDy;
    nDy := n;
END_IF
n := 0;
IF nDx <> 0 THEN
    n := DoomDiv(nDy, nDx);
END_IF
dwTurn := pArcTan[DoomShr(n, 5)] + ANG90;
nHyp := DoomDiv(nDx, pSine[DWORD_TO_DINT(SHR(dwTurn, 19))]);
dwTurn := ANG90 - dwOffset;
nWallDistance := DoomMul(nHyp, pSine[DWORD_TO_DINT(SHR(dwTurn, 19))]);

arWalls[nWalls].nSeg := nSeg;
arWalls[nWalls].nX1 := nStart;
arWalls[nWalls].nX2 := nStop;
dwTurn := dwViewAngle + ardwXToAngle[nStart];
nScale := ScaleAt(dwTurn);
arWalls[nWalls].nScale1 := nScale;
arWalls[nWalls].nScale2 := nScale;
IF nStop > nStart THEN
    dwTurn := dwViewAngle + ardwXToAngle[nStop];
    arWalls[nWalls].nScale2 := ScaleAt(dwTurn);
    nScaleStep := (arWalls[nWalls].nScale2 - nScale) / (nStop - nStart);
    arWalls[nWalls].nScaleStep := nScaleStep;
END_IF

// Which parts have a texture, and where does the texture start?
nFloor := pSectors[nFront].nFloor;
nCeiling := pSectors[nFront].nCeiling;
nTop := nCeiling - nViewZ;
nBottom := nFloor - nViewZ;
nMidTexture := 0;
nTopTexture := 0;
nBottomTexture := 0;
xMasked := FALSE;
arWalls[nWalls].nMasked := -1;
IF nBack < 0 THEN
    nMidTexture := pLink^.pTextureNow[pSides[nSide].nMiddle];
    xMarkFloor := TRUE;
    xMarkCeiling := TRUE;
    IF (wFlags AND 16) <> 0 THEN
        nMidTexMid := nFloor + arnTexHeight[pSides[nSide].nMiddle] - nViewZ;
    ELSE
        nMidTexMid := nTop;
    END_IF
    nMidTexMid := nMidTexMid + pSides[nSide].nOffsetY;
    arWalls[nWalls].xHidesLow := TRUE;
    arWalls[nWalls].xHidesHigh := TRUE;
    arWalls[nWalls].nTopClip := CLIP_HEIGHT;
    arWalls[nWalls].nBottomClip := CLIP_NONE;
    arWalls[nWalls].nLowHeight := 2147483647;
    arWalls[nWalls].nHighHeight := -2147483647;
ELSE
    nBackFloor := pSectors[nBack].nFloor;
    nBackCeiling := pSectors[nBack].nCeiling;
    arWalls[nWalls].nTopClip := -1;
    arWalls[nWalls].nBottomClip := -1;
    arWalls[nWalls].xHidesLow := FALSE;
    arWalls[nWalls].xHidesHigh := FALSE;
    IF nFloor > nBackFloor THEN
        arWalls[nWalls].xHidesLow := TRUE;
        arWalls[nWalls].nLowHeight := nFloor;
    ELSIF nBackFloor > nViewZ THEN
        arWalls[nWalls].xHidesLow := TRUE;
        arWalls[nWalls].nLowHeight := 2147483647;
    END_IF
    IF nCeiling < nBackCeiling THEN
        arWalls[nWalls].xHidesHigh := TRUE;
        arWalls[nWalls].nHighHeight := nCeiling;
    ELSIF nBackCeiling < nViewZ THEN
        arWalls[nWalls].xHidesHigh := TRUE;
        arWalls[nWalls].nHighHeight := -2147483647;
    END_IF
    IF nBackCeiling <= nFloor THEN
        arWalls[nWalls].nBottomClip := CLIP_NONE;
        arWalls[nWalls].nLowHeight := 2147483647;
        arWalls[nWalls].xHidesLow := TRUE;
    END_IF
    IF nBackFloor >= nCeiling THEN
        arWalls[nWalls].nTopClip := CLIP_HEIGHT;
        arWalls[nWalls].nHighHeight := -2147483647;
        arWalls[nWalls].xHidesHigh := TRUE;
    END_IF
    nHigh := nBackCeiling - nViewZ;
    nLow := nBackFloor - nViewZ;
    IF (pSectors[nFront].nCeilingPic = nSkyFlat) AND (pSectors[nBack].nCeilingPic = nSkyFlat) THEN
        nTop := nHigh; // sky next to sky: no wall in between
    END_IF
    xMarkFloor := (nLow <> nBottom) OR (pSectors[nBack].nFloorPic <> pSectors[nFront].nFloorPic) OR (pSectors[nBack].nLight <> pSectors[nFront].nLight);
    xMarkCeiling := (nHigh <> nTop) OR (pSectors[nBack].nCeilingPic <> pSectors[nFront].nCeilingPic) OR (pSectors[nBack].nLight <> pSectors[nFront].nLight);
    IF (nBackCeiling <= nFloor) OR (nBackFloor >= nCeiling) THEN
        xMarkFloor := TRUE;
        xMarkCeiling := TRUE;
    END_IF
    IF nHigh < nTop THEN
        nTopTexture := pLink^.pTextureNow[pSides[nSide].nTop];
        IF (wFlags AND 8) <> 0 THEN
            nTopTexMid := nTop;
        ELSE
            nTopTexMid := nBackCeiling + arnTexHeight[pSides[nSide].nTop] - nViewZ;
        END_IF
    END_IF
    IF nLow > nBottom THEN
        nBottomTexture := pLink^.pTextureNow[pSides[nSide].nBottom];
        IF (wFlags AND 16) <> 0 THEN
            nBottomTexMid := nTop;
        ELSE
            nBottomTexMid := nLow;
        END_IF
    END_IF
    nTopTexMid := nTopTexMid + pSides[nSide].nOffsetY;
    nBottomTexMid := nBottomTexMid + pSides[nSide].nOffsetY;
    IF (pSides[nSide].nMiddle <> 0) AND (nClip + nStop - nStart + 1 <= MAX_CLIP) THEN
        xMasked := TRUE; // a fence or grating, drawn later
        nMaskedClip := nClip - nStart;
        arWalls[nWalls].nMasked := nMaskedClip;
        nClip := nClip + nStop - nStart + 1;
    END_IF
END_IF

xTextured := xMasked OR (nMidTexture <> 0) OR (nTopTexture <> 0) OR (nBottomTexture <> 0);
IF xTextured THEN
    dwTurn := dwNormal - dwWallAngle1;
    nWallOffset := DoomMul(nHyp, pSine[DWORD_TO_DINT(SHR(dwOffset, 19))]);
    IF dwTurn < ANG180 THEN
        nWallOffset := -nWallOffset;
    END_IF
    nWallOffset := nWallOffset + pSides[nSide].nOffsetX + INT_TO_DINT(pSeg^.iOffset) * 65536;
    dwCenterAngle := ANG90 + dwViewAngle - dwNormal;
    IF nFixed = 0 THEN
        nLightRow := WallLight(pSeg, nFront);
    END_IF
END_IF

// Floors above the eyes and ceilings below them cannot be seen
IF nFloor >= nViewZ THEN
    xMarkFloor := FALSE;
END_IF
IF (nCeiling <= nViewZ) AND (pSectors[nFront].nCeilingPic <> nSkyFlat) THEN
    xMarkCeiling := FALSE;
END_IF

// The edges on the screen, with 12 binary places, and their change per column
nTop := DoomShr(nTop, 4);
nBottom := DoomShr(nBottom, 4);
nCenter := nCenterYFrac / 16;
nTopStep := -DoomMul(nScaleStep, nTop);
nTopFrac := nCenter - DoomMul(nTop, nScale);
nBottomStep := -DoomMul(nScaleStep, nBottom);
nBottomFrac := nCenter - DoomMul(nBottom, nScale);
IF nBack >= 0 THEN
    nHigh := DoomShr(nHigh, 4);
    nLow := DoomShr(nLow, 4);
    IF nHigh < nTop THEN
        nPixHigh := nCenter - DoomMul(nHigh, nScale);
        nPixHighStep := -DoomMul(nScaleStep, nHigh);
    END_IF
    IF nLow > nBottom THEN
        nPixLow := nCenter - DoomMul(nLow, nScale);
        nPixLowStep := -DoomMul(nScaleStep, nLow);
    END_IF
END_IF
IF xMarkCeiling THEN
    nCeilingFlat := CheckFlat(nCeilingFlat, nStart, nStop);
END_IF
IF xMarkFloor THEN
    nFloorFlat := CheckFlat(nFloorFlat, nStart, nStop);
END_IF

DrawWallColumns(nStart, nStop);

// Remember what is open above and below, for the sprites behind this wall
IF (arWalls[nWalls].xHidesHigh OR xMasked) AND (arWalls[nWalls].nTopClip < 0) THEN
    IF nClip + nStop - nStart + 1 <= MAX_CLIP THEN
        arWalls[nWalls].nTopClip := nClip - nStart;
        FOR x := nStart TO nStop DO
            ariClip[nClip] := DINT_TO_INT(arnCeilingClip[x]);
            nClip := nClip + 1;
        END_FOR
    ELSE
        arWalls[nWalls].nTopClip := CLIP_NONE;
    END_IF
END_IF
IF (arWalls[nWalls].xHidesLow OR xMasked) AND (arWalls[nWalls].nBottomClip < 0) THEN
    IF nClip + nStop - nStart + 1 <= MAX_CLIP THEN
        arWalls[nWalls].nBottomClip := nClip - nStart;
        FOR x := nStart TO nStop DO
            ariClip[nClip] := DINT_TO_INT(arnFloorClip[x]);
            nClip := nClip + 1;
        END_FOR
    ELSE
        arWalls[nWalls].nBottomClip := CLIP_HEIGHT;
    END_IF
END_IF
IF xMasked AND NOT arWalls[nWalls].xHidesHigh THEN
    arWalls[nWalls].xHidesHigh := TRUE;
    arWalls[nWalls].nHighHeight := -2147483647;
END_IF
IF xMasked AND NOT arWalls[nWalls].xHidesLow THEN
    arWalls[nWalls].xHidesLow := TRUE;
    arWalls[nWalls].nLowHeight := 2147483647;
END_IF
nWalls := nWalls + 1;
''', None),
("method", "DrawWallColumns", '''// ---- the columns of a wall: mark ceiling and floor, draw up to 3 textures
METHOD PRIVATE DrawWallColumns
VAR_INPUT
    nStart : DINT;
    nStop : DINT;
END_VAR
VAR
    x : DINT;
    nYl : DINT;
    nYh : DINT;
    nMid : DINT;
    nTop : DINT;
    nBottom : DINT;
    nCeil : DINT;
    nFloor : DINT;
    nCeilingRow : DINT;
    nFloorRow : DINT;
    n : DINT;
    dwT : DWORD;
    nTexColumn : DINT;
END_VAR
''', '''nCeilingRow := nCeilingFlat * ROW + 1;
nFloorRow := nFloorFlat * ROW + 1;
nTexColumn := 0;
FOR x := nStart TO nStop DO
    nCeil := arnCeilingClip[x];
    nFloor := arnFloorClip[x];
    dwT := DINT_TO_DWORD(nTopFrac);
    dwT := dwT + 16#80000FFF;
    nYl := DWORD_TO_DINT(SHR(dwT, 12)) - 524288;
    IF nYl <= nCeil THEN
        nYl := nCeil + 1;
    END_IF
    IF xMarkCeiling THEN
        nBottom := nYl - 1;
        IF nBottom >= nFloor THEN
            nBottom := nFloor - 1;
        END_IF
        IF nCeil < nBottom THEN
            arbTop[nCeilingRow + x] := DINT_TO_BYTE(nCeil + 1);
            arbBottom[nCeilingRow + x] := DINT_TO_BYTE(nBottom);
        END_IF
    END_IF
    dwT := DINT_TO_DWORD(nBottomFrac);
    dwT := dwT + SIGN;
    nYh := DWORD_TO_DINT(SHR(dwT, 12)) - 524288;
    IF nYh >= nFloor THEN
        nYh := nFloor - 1;
    END_IF
    IF xMarkFloor THEN
        nTop := nYh + 1;
        IF nTop <= nCeil THEN
            nTop := nCeil + 1;
        END_IF
        IF nTop < nFloor THEN
            arbTop[nFloorRow + x] := DINT_TO_BYTE(nTop);
            arbBottom[nFloorRow + x] := DINT_TO_BYTE(nFloor - 1);
        END_IF
    END_IF

    IF xTextured THEN
        dwT := dwCenterAngle + ardwXToAngle[x];
        n := nWallOffset - DoomMul(pTangent[DWORD_TO_DINT(SHR(dwT, 19) AND 4095)], nWallDistance);
        nTexColumn := DWORD_TO_DINT(SHR(DINT_TO_DWORD(n), 16));
        dcX := x;
        IF nScale > 0 THEN
            IF nFixed <> 0 THEN
                dcMap := nFixed;
            ELSE
                dcMap := arnWallLight[nLightRow + MIN(nScale / 4096, 47)];
            END_IF
            dcStep := 16#FFFFFFFF;
            dcStep := dcStep / DINT_TO_DWORD(nScale);
        END_IF
    END_IF

    IF nMidTexture <> 0 THEN
        dcYl := nYl;
        dcYh := nYh;
        dcTexMid := nMidTexMid;
        dcSource := arnColumn[arnTexFirst[nMidTexture] + DWORD_TO_DINT(DINT_TO_DWORD(nTexColumn) AND DINT_TO_DWORD(arnTexMask[nMidTexture]))];
        DrawColumn();
        nCeil := nHeight;
        nFloor := -1;
    ELSE
        IF nTopTexture <> 0 THEN
            dwT := DINT_TO_DWORD(nPixHigh);
            dwT := dwT + SIGN;
            nMid := DWORD_TO_DINT(SHR(dwT, 12)) - 524288;
            nPixHigh := nPixHigh + nPixHighStep;
            IF nMid >= nFloor THEN
                nMid := nFloor - 1;
            END_IF
            IF nMid >= nYl THEN
                dcYl := nYl;
                dcYh := nMid;
                dcTexMid := nTopTexMid;
                dcSource := arnColumn[arnTexFirst[nTopTexture] + DWORD_TO_DINT(DINT_TO_DWORD(nTexColumn) AND DINT_TO_DWORD(arnTexMask[nTopTexture]))];
                DrawColumn();
                nCeil := nMid;
            ELSE
                nCeil := nYl - 1;
            END_IF
        ELSIF xMarkCeiling THEN
            nCeil := nYl - 1;
        END_IF
        IF nBottomTexture <> 0 THEN
            dwT := DINT_TO_DWORD(nPixLow);
            dwT := dwT + 16#80000FFF;
            nMid := DWORD_TO_DINT(SHR(dwT, 12)) - 524288;
            nPixLow := nPixLow + nPixLowStep;
            IF nMid <= nCeil THEN
                nMid := nCeil + 1;
            END_IF
            IF nMid <= nYh THEN
                dcYl := nMid;
                dcYh := nYh;
                dcTexMid := nBottomTexMid;
                dcSource := arnColumn[arnTexFirst[nBottomTexture] + DWORD_TO_DINT(DINT_TO_DWORD(nTexColumn) AND DINT_TO_DWORD(arnTexMask[nBottomTexture]))];
                DrawColumn();
                nFloor := nMid;
            ELSE
                nFloor := nYh + 1;
            END_IF
        ELSIF xMarkFloor THEN
            nFloor := nYh + 1;
        END_IF
        IF xMasked THEN
            ariClip[nMaskedClip + x] := DWORD_TO_INT(DINT_TO_DWORD(nTexColumn));
        END_IF
    END_IF
    arnCeilingClip[x] := nCeil;
    arnFloorClip[x] := nFloor;
    nScale := nScale + nScaleStep;
    nTopFrac := nTopFrac + nTopStep;
    nBottomFrac := nBottomFrac + nBottomStep;
END_FOR
''', None),
("method", "DrawColumn", '''// ---- draw one column of a wall or sprite, from dcYl to dcYh
METHOD PRIVATE DrawColumn
VAR
    pTo : POINTER TO BYTE;
    pFrom : POINTER TO BYTE;
    pMap : POINTER TO BYTE;
    dwFrac : DWORD;
    dwStep : DWORD;
    y : DINT;
END_VAR
''', '''IF (dcYl > dcYh) OR (dcYl < 0) OR (dcYh >= nHeight) THEN
    RETURN;
END_IF
pFrom := ADR(pWad[dcSource]);
pMap := ADR(pWad[dcMap]);
dwStep := dcStep;
dwFrac := DINT_TO_DWORD(dcYl - nCenterY);
dwFrac := dwFrac * dwStep;
dwFrac := dwFrac + DINT_TO_DWORD(dcTexMid);
IF nDetail = 0 THEN
    pTo := ADR(pFirst[dcYl * 320 + dcX]);
    FOR y := dcYl TO dcYh DO
        pTo^ := pMap[pFrom[SHR(dwFrac, 16) AND 127]];
        pTo := pTo + 320;
        dwFrac := dwFrac + dwStep;
    END_FOR
ELSE
    pTo := ADR(pFirst[dcYl * 320 + dcX * 2]);
    FOR y := dcYl TO dcYh DO
        pTo[0] := pMap[pFrom[SHR(dwFrac, 16) AND 127]];
        pTo[1] := pTo[0];
        pTo := pTo + 320;
        dwFrac := dwFrac + dwStep;
    END_FOR
END_IF
''', None),
("method", "DrawShadowColumn", '''// ---- a shadow monster: shake and darken what is behind it
METHOD PRIVATE DrawShadowColumn
VAR
    pTo : POINTER TO BYTE;
    pMap : POINTER TO BYTE;
    y : DINT;
END_VAR
''', '''IF dcYl = 0 THEN
    dcYl := 1;
END_IF
IF dcYh = nHeight - 1 THEN
    dcYh := nHeight - 2;
END_IF
IF (dcYl > dcYh) OR (dcYl < 0) OR (dcYh >= nHeight) THEN
    RETURN;
END_IF
pMap := ADR(pWad[nColorMap + 1536]);
IF nDetail = 0 THEN
    pTo := ADR(pFirst[dcYl * 320 + dcX]);
ELSE
    pTo := ADR(pFirst[dcYl * 320 + dcX * 2]);
END_IF
FOR y := dcYl TO dcYh DO
    pTo[0] := pMap[pTo[arnFuzz[nFuzz]]];
    IF nDetail = 1 THEN
        pTo[1] := pMap[pTo[arnFuzz[nFuzz] + 1]];
    END_IF
    nFuzz := nFuzz + 1;
    IF nFuzz = 50 THEN
        nFuzz := 0;
    END_IF
    pTo := pTo + 320;
END_FOR
''', None),
("method", "DrawFlats", '''// ---- draw all floors and ceilings, and the sky
METHOD PRIVATE DrawFlats
VAR
    i : DINT;
    x : DINT;
    n : DINT;
    nRow : DINT;
    dwTurn : DWORD;
    nTexture : DINT;
    t1 : DINT;
    b1 : DINT;
    t2 : DINT;
    b2 : DINT;
END_VAR
''', '''FOR i := 0 TO nFlats - 1 DO
    nRow := i * ROW + 1;
    IF arnFlatMin[i] > arnFlatMax[i] THEN
        ; // nothing to see
    ELSIF arnFlatPic[i] = nSkyFlat THEN
        dcStep := DINT_TO_DWORD(nWeaponStep);
        IF nDetail = 1 THEN
            dcStep := SHR(dcStep, 1);
        END_IF
        dcMap := nColorMap;
        dcTexMid := 6553600;
        nTexture := pLink^.nSkyTexture;
        FOR x := arnFlatMin[i] TO arnFlatMax[i] DO
            dcYl := BYTE_TO_DINT(arbTop[nRow + x]);
            dcYh := BYTE_TO_DINT(arbBottom[nRow + x]);
            IF dcYl <= dcYh THEN
                dwTurn := dwViewAngle + ardwXToAngle[x];
                dcX := x;
                dcSource := arnColumn[arnTexFirst[nTexture] + DWORD_TO_DINT(SHR(dwTurn, 22) AND DINT_TO_DWORD(arnTexMask[nTexture]))];
                DrawColumn();
            END_IF
        END_FOR
    ELSE
        n := pLink^.pFlatNow[arnFlatPic[i]];
        pFlat := ADR(pWad[Position(nFirstFlat + LIMIT(0, n, nFlatLumps - 1))]);
        nPlaneHeight := arnFlatHeight[i] - nViewZ;
        nPlaneHeight := ABS(nPlaneHeight);
        nPlaneLight := LIMIT(0, DoomShr(arnFlatBright[i], 4) + nExtraLight, 15) * 128;
        arbTop[nRow + arnFlatMin[i] - 1] := 255;
        arbTop[nRow + arnFlatMax[i] + 1] := 255;
        // Turn columns into rows: a row ends where the next column misses it
        t1 := 255;
        b1 := 0;
        FOR x := arnFlatMin[i] TO arnFlatMax[i] + 1 DO
            t2 := BYTE_TO_DINT(arbTop[nRow + x]);
            b2 := BYTE_TO_DINT(arbBottom[nRow + x]);
            IF t2 = 255 THEN
                b2 := 0; // nothing here
            END_IF
            n := t2;
            nTexture := b2; // keep them, they are the t1 and b1 of the next column
            WHILE (t1 < t2) AND (t1 <= b1) DO
                DrawRow(t1, arnSpanStart[t1], x - 1);
                t1 := t1 + 1;
            END_WHILE
            WHILE (b1 > b2) AND (b1 >= t1) DO
                DrawRow(b1, arnSpanStart[b1], x - 1);
                b1 := b1 - 1;
            END_WHILE
            WHILE (t2 < t1) AND (t2 <= b2) DO
                arnSpanStart[t2] := x;
                t2 := t2 + 1;
            END_WHILE
            WHILE (b2 > b1) AND (b2 >= t2) DO
                arnSpanStart[b2] := x;
                b2 := b2 - 1;
            END_WHILE
            t1 := n;
            b1 := nTexture;
        END_FOR
    END_IF
END_FOR
''', None),
("method", "DrawRow", '''// ---- draw one row of a floor or ceiling
METHOD PRIVATE DrawRow
VAR_INPUT
    y : DINT;
    nX1 : DINT;
    nX2 : DINT;
END_VAR
VAR
    nDistance : DINT;
    nLength : DINT;
    nX : DINT;
    nY : DINT;
    n : DINT;
    dwAngle : DWORD;
    dwPos : DWORD;
    dwStep : DWORD;
    pTo : POINTER TO BYTE;
    pFrom : POINTER TO BYTE;
    pMap : POINTER TO BYTE;
    x : DINT;
END_VAR
''', '''IF nPlaneHeight <> arnRowHeight[y] THEN
    arnRowHeight[y] := nPlaneHeight;
    nDistance := DoomMul(nPlaneHeight, arnRowSlope[y]);
    arnRowDistance[y] := nDistance;
    arnRowStepX[y] := DoomMul(nDistance, nBaseX);
    arnRowStepY[y] := DoomMul(nDistance, nBaseY);
ELSE
    nDistance := arnRowDistance[y];
END_IF
nLength := DoomMul(nDistance, arnDistScale[nX1]);
dwAngle := dwViewAngle + ardwXToAngle[nX1];
n := DWORD_TO_DINT(SHR(dwAngle, 19));
nX := nViewX + DoomMul(pSine[n + 2048], nLength);
nY := -nViewY - DoomMul(pSine[n], nLength);
IF nFixed <> 0 THEN
    pMap := ADR(pWad[nFixed]);
ELSE
    pMap := ADR(pWad[arnFlatLight[nPlaneLight + MIN(DWORD_TO_DINT(SHR(DINT_TO_DWORD(nDistance), 20)), 127)]]);
END_IF

// Position in the 64 x 64 picture: x in the high 16 bits, y in the low 16 bits
dwPos := SHL(DINT_TO_DWORD(nX), 10) AND 16#FFFF0000;
dwPos := dwPos OR (SHR(DINT_TO_DWORD(nY), 6) AND 16#FFFF);
dwStep := SHL(DINT_TO_DWORD(arnRowStepX[y]), 10) AND 16#FFFF0000;
dwStep := dwStep OR (SHR(DINT_TO_DWORD(arnRowStepY[y]), 6) AND 16#FFFF);
pFrom := pFlat;
IF nDetail = 0 THEN
    pTo := ADR(pFirst[y * 320 + nX1]);
    FOR x := nX1 TO nX2 DO
        pTo^ := pMap[pFrom[SHR(dwPos, 26) OR (SHR(dwPos, 4) AND 4032)]];
        pTo := pTo + 1;
        dwPos := dwPos + dwStep;
    END_FOR
ELSE
    pTo := ADR(pFirst[y * 320 + nX1 * 2]);
    FOR x := nX1 TO nX2 DO
        pTo[0] := pMap[pFrom[SHR(dwPos, 26) OR (SHR(dwPos, 4) AND 4032)]];
        pTo[1] := pTo[0];
        pTo := pTo + 2;
        dwPos := dwPos + dwStep;
    END_FOR
END_IF
''', None),
("method", "AddThings", '''// ---- the things in the front sector: put them on the list of sprites
METHOD PRIVATE AddThings
VAR
    i : DINT;
    nLight : DINT;
END_VAR
''', '''IF (nFront >= 8192) OR arxSectorDone[nFront MOD 8192] THEN
    RETURN;
END_IF
arxSectorDone[nFront] := TRUE;
nLight := LIMIT(0, DoomShr(pSectors[nFront].nLight, 4) + nExtraLight, 15) * 48;
FOR i := pSectors[nFront].nFirstThing TO pSectors[nFront].nFirstThing + pSectors[nFront].nThings - 1 DO
    AddThing(ADR(pLink^.pThings[i]), nLight);
END_FOR
''', None),
("method", "SpriteFrame", '''// ---- position in arnSprFrame, -1 = this sprite does not exist
METHOD PRIVATE SpriteFrame : DINT
VAR_INPUT
    nSprite : DINT;
    dwFrame : DWORD;
END_VAR
VAR
    nFrame : DINT;
END_VAR
''', '''nFrame := DWORD_TO_DINT(dwFrame AND 32767);
SpriteFrame := -1;
IF (nSprite >= 0) AND (nSprite < MAX_SPRITES) AND (nFrame < 32) THEN
    SpriteFrame := (nSprite * 32 + nFrame) * 8;
END_IF
''', "DINT"),
("method", "AddThing", '''// ---- where on the screen is this thing?
METHOD PRIVATE AddThing
VAR_INPUT
    pThing : POINTER TO ST_DoomThing;
    nLight : DINT;
END_VAR
VAR
    nDx : DINT;
    nDy : DINT;
    nTz : DINT;
    nTx : DINT;
    nT : DINT;
    nXScale : DINT;
    nX1 : DINT;
    nX2 : DINT;
    nPatch : DINT;
    nFrame : DINT;
    nIndex : DINT;
    nInverse : DINT;
    dwTurn : DWORD;
    xMirror : BOOL;
    pPatch : POINTER TO INT;
END_VAR
''', '''nDx := pThing^.nX - nViewX;
nDy := pThing^.nY - nViewY;
nTz := DoomMul(nDx, nViewCos) + DoomMul(nDy, nViewSin);
IF nTz < 262144 THEN
    RETURN; // behind the player
END_IF
nXScale := DoomDiv(nCenterXFrac, nTz);
nTx := DoomMul(nDx, nViewSin) - DoomMul(nDy, nViewCos);
nT := nTz * 4;
IF ABS(nTx) > nT THEN
    RETURN; // too far to the side
END_IF

nFrame := SpriteFrame(pThing^.nSprite, pThing^.dwFrame);
IF nFrame < 0 THEN
    RETURN;
END_IF
IF arxSprTurns[nFrame / 8] THEN
    // 8 pictures: which side does it show?
    dwTurn := PointAngle(pThing^.nX, pThing^.nY);
    dwTurn := dwTurn - pThing^.dwAngle + 16#90000000;
    nFrame := nFrame + DWORD_TO_DINT(SHR(dwTurn, 29));
END_IF
nPatch := arnSprFrame[nFrame];
IF nPatch = 0 THEN
    RETURN;
END_IF
xMirror := arxSprMirror[nFrame];
pPatch := ADR(pWad[nPatch]); // width, height, left, top

nTx := nTx - INT_TO_DINT(pPatch[2]) * 65536;
nX1 := DoomShr(nCenterXFrac + DoomMul(nTx, nXScale), 16);
IF nX1 > nWidth THEN
    RETURN;
END_IF
nTx := nTx + INT_TO_DINT(pPatch[0]) * 65536;
nX2 := DoomShr(nCenterXFrac + DoomMul(nTx, nXScale), 16) - 1;
IF nX2 < 0 THEN
    RETURN;
END_IF

IF nShown < MAX_VISIBLE THEN
    nIndex := nShown;
    nShown := nShown + 1;
ELSE
    RETURN;
END_IF
arVisible[nIndex].nScale := nXScale;
IF nDetail = 1 THEN
    arVisible[nIndex].nScale := nXScale * 2;
END_IF
arVisible[nIndex].nX := pThing^.nX;
arVisible[nIndex].nY := pThing^.nY;
arVisible[nIndex].nZ := pThing^.nZ;
arVisible[nIndex].nZTop := pThing^.nZ + INT_TO_DINT(pPatch[3]) * 65536;
arVisible[nIndex].nMiddle := arVisible[nIndex].nZTop - nViewZ;
arVisible[nIndex].nX1 := MAX(nX1, 0);
arVisible[nIndex].nX2 := MIN(nX2, nWidth - 1);
nInverse := DoomDiv(65536, nXScale);
IF xMirror THEN
    arVisible[nIndex].nStart := INT_TO_DINT(pPatch[0]) * 65536 - 1;
    arVisible[nIndex].nStep := -nInverse;
ELSE
    arVisible[nIndex].nStart := 0;
    arVisible[nIndex].nStep := nInverse;
END_IF
IF nX1 < 0 THEN
    arVisible[nIndex].nStart := arVisible[nIndex].nStart - arVisible[nIndex].nStep * nX1;
END_IF
arVisible[nIndex].nPatch := nPatch;
IF (pThing^.dwFlags AND 16#40000) <> 0 THEN
    arVisible[nIndex].nMap := -1;
ELSIF nFixed <> 0 THEN
    arVisible[nIndex].nMap := nFixed;
ELSIF (pThing^.dwFrame AND 16#8000) <> 0 THEN
    arVisible[nIndex].nMap := nColorMap;
ELSE
    nT := nXScale / 4096;
    IF nDetail = 1 THEN
        nT := nXScale / 2048;
    END_IF
    arVisible[nIndex].nMap := arnWallLight[nLight + MIN(nT, 47)];
END_IF
''', None),
("method", "DrawSprites", '''// ---- draw sprites from far to near, then the fences, then the weapon
METHOD PRIVATE DrawSprites
VAR
    i : DINT;
    n : DINT;
    nBest : DINT;
    nBestScale : DINT;
END_VAR
''', '''FOR i := 0 TO nShown - 1 DO
    arxSorted[i] := FALSE;
END_FOR
FOR n := 1 TO nShown DO
    nBest := -1;
    nBestScale := 2147483647;
    FOR i := 0 TO nShown - 1 DO
        IF NOT arxSorted[i] THEN
            IF (nBest < 0) OR (arVisible[i].nScale < nBestScale) THEN
                nBestScale := arVisible[i].nScale;
                nBest := i;
            END_IF
        END_IF
    END_FOR
    arxSorted[nBest] := TRUE;
    DrawBehindWalls(nBest);
END_FOR
FOR i := nWalls - 1 TO 0 BY -1 DO
    IF arWalls[i].nMasked >= 0 THEN
        DrawFence(i, arWalls[i].nX1, arWalls[i].nX2);
    END_IF
END_FOR
IF pLink^.nSideView = 0 THEN
    DrawWeapon(0);
    DrawWeapon(4);
END_IF
''', None),
("method", "DrawBehindWalls", '''// ---- find the walls in front of a sprite, cut it off there and draw it
METHOD PRIVATE DrawBehindWalls
VAR_INPUT
    nIndex : DINT;
END_VAR
VAR
    i : DINT;
    x : DINT;
    nX1 : DINT;
    nX2 : DINT;
    nR1 : DINT;
    nR2 : DINT;
    nBig : DINT;
    nSmall : DINT;
    nSize : DINT;
    n1 : DINT;
    n2 : DINT;
    xBehind : BOOL;
    pSeg : POINTER TO ST_MapSeg;
END_VAR
''', '''nX1 := arVisible[nIndex].nX1;
nX2 := arVisible[nIndex].nX2;
nSize := arVisible[nIndex].nScale;
FOR x := nX1 TO nX2 DO
    ariClip[CLIP_BOTTOM + x] := -2;
    ariClip[CLIP_TOP + x] := -2;
END_FOR
FOR i := nWalls - 1 TO 0 BY -1 DO
    IF (arWalls[i].nX1 <= nX2) AND (arWalls[i].nX2 >= nX1) AND (arWalls[i].xHidesLow OR arWalls[i].xHidesHigh OR (arWalls[i].nMasked >= 0)) THEN
        nR1 := MAX(arWalls[i].nX1, nX1);
        nR2 := MIN(arWalls[i].nX2, nX2);
        nBig := MAX(arWalls[i].nScale1, arWalls[i].nScale2);
        nSmall := MIN(arWalls[i].nScale1, arWalls[i].nScale2);
        xBehind := nBig < nSize;
        IF (NOT xBehind) AND (nSmall < nSize) THEN
            pSeg := ADR(pSegs[arWalls[i].nSeg]);
            n1 := WORD_TO_DINT(pSeg^.wVertex1) * 2;
            n2 := WORD_TO_DINT(pSeg^.wVertex2) * 2;
            xBehind := PointSide(INT_TO_DINT(pVertex[n1]) * 65536, INT_TO_DINT(pVertex[n1 + 1]) * 65536, (INT_TO_DINT(pVertex[n2]) - INT_TO_DINT(pVertex[n1])) * 65536, (INT_TO_DINT(pVertex[n2 + 1]) - INT_TO_DINT(pVertex[n1 + 1])) * 65536, arVisible[nIndex].nX, arVisible[nIndex].nY) = 0;
        END_IF
        IF xBehind THEN
            // The wall is behind the sprite; a fence there must be drawn first
            IF arWalls[i].nMasked >= 0 THEN
                DrawFence(i, nR1, nR2);
            END_IF
        ELSE
            IF arWalls[i].xHidesLow AND (arVisible[nIndex].nZ < arWalls[i].nLowHeight) THEN
                FOR x := nR1 TO nR2 DO
                    IF ariClip[CLIP_BOTTOM + x] = -2 THEN
                        ariClip[CLIP_BOTTOM + x] := ariClip[arWalls[i].nBottomClip + x];
                    END_IF
                END_FOR
            END_IF
            IF arWalls[i].xHidesHigh AND (arVisible[nIndex].nZTop > arWalls[i].nHighHeight) THEN
                FOR x := nR1 TO nR2 DO
                    IF ariClip[CLIP_TOP + x] = -2 THEN
                        ariClip[CLIP_TOP + x] := ariClip[arWalls[i].nTopClip + x];
                    END_IF
                END_FOR
            END_IF
        END_IF
    END_IF
END_FOR
FOR x := nX1 TO nX2 DO
    IF ariClip[CLIP_BOTTOM + x] = -2 THEN
        ariClip[CLIP_BOTTOM + x] := DINT_TO_INT(nHeight);
    END_IF
    IF ariClip[CLIP_TOP + x] = -2 THEN
        ariClip[CLIP_TOP + x] := -1;
    END_IF
END_FOR
nBottomClip := CLIP_BOTTOM;
nTopClip := CLIP_TOP;
DrawSprite(nIndex);
''', None),
("method", "DrawSprite", '''// ---- draw all columns of a sprite
METHOD PRIVATE DrawSprite
VAR_INPUT
    nIndex : DINT;
END_VAR
VAR
    x : DINT;
    n : DINT;
    nFrac : DINT;
    pOffset : POINTER TO DINT;
    pPatch : POINTER TO INT;
END_VAR
''', '''pPatch := ADR(pWad[arVisible[nIndex].nPatch]);
pOffset := ADR(pWad[arVisible[nIndex].nPatch + 8]);
dcMap := arVisible[nIndex].nMap;
dcStep := DINT_TO_DWORD(ABS(arVisible[nIndex].nStep));
IF nDetail = 1 THEN
    dcStep := SHR(dcStep, 1);
END_IF
dcTexMid := arVisible[nIndex].nMiddle;
nSpriteScale := arVisible[nIndex].nScale;
nSpriteTop := nCenterYFrac - DoomMul(dcTexMid, nSpriteScale);
nFrac := arVisible[nIndex].nStart;
FOR x := arVisible[nIndex].nX1 TO arVisible[nIndex].nX2 DO
    n := DoomShr(nFrac, 16);
    IF (n >= 0) AND (n < INT_TO_DINT(pPatch[0])) THEN
        dcX := x;
        DrawPosts(arVisible[nIndex].nPatch + pOffset[n]);
    END_IF
    nFrac := nFrac + arVisible[nIndex].nStep;
END_FOR
''', None),
("method", "DrawPosts", '''// ---- a column with holes: draw its pieces
METHOD PRIVATE DrawPosts
VAR_INPUT
    nPosition : DINT;
END_VAR
VAR
    pPost : POINTER TO BYTE;
    nTop : DINT;
    nBottom : DINT;
    nMiddle : DINT;
    nLow : DINT;
    nHigh : DINT;
END_VAR
''', '''nMiddle := dcTexMid;
nLow := INT_TO_DINT(ariClip[nBottomClip + dcX]);
nHigh := INT_TO_DINT(ariClip[nTopClip + dcX]);
pPost := ADR(pWad[nPosition]);
WHILE pPost[0] <> 255 DO
    nTop := nSpriteTop + nSpriteScale * BYTE_TO_DINT(pPost[0]);
    nBottom := nTop + nSpriteScale * BYTE_TO_DINT(pPost[1]);
    dcYl := DoomShr(nTop + 65535, 16);
    dcYh := DoomShr(nBottom - 1, 16);
    IF dcYh >= nLow THEN
        dcYh := nLow - 1;
    END_IF
    IF dcYl <= nHigh THEN
        dcYl := nHigh + 1;
    END_IF
    IF dcYl <= dcYh THEN
        dcSource := nPosition + 3;
        dcTexMid := nMiddle - BYTE_TO_DINT(pPost[0]) * 65536;
        IF dcMap < 0 THEN
            DrawShadowColumn();
        ELSE
            DrawColumn();
        END_IF
    END_IF
    nPosition := nPosition + BYTE_TO_DINT(pPost[1]) + 4;
    pPost := ADR(pWad[nPosition]);
END_WHILE
dcTexMid := nMiddle;
''', None),
("method", "DrawFence", '''// ---- a wall texture with holes, such as a fence
METHOD PRIVATE DrawFence
VAR_INPUT
    nWall : DINT;
    nX1 : DINT;
    nX2 : DINT;
END_VAR
VAR
    pSeg : POINTER TO ST_MapSeg;
    pLine : POINTER TO ST_MapLine;
    nMySide : DINT;
    nMyFront : DINT;
    nMyBack : DINT;
    nTexture : DINT;
    nRow : DINT;
    nColumn : DINT;
    nMasked : DINT;
    x : DINT;
END_VAR
''', '''pSeg := ADR(pSegs[arWalls[nWall].nSeg]);
pLine := ADR(pLines[WORD_TO_DINT(pSeg^.wLine)]);
nMySide := WORD_TO_DINT(pLine^.arSide[WORD_TO_DINT(pSeg^.wSide)]);
nMyFront := pSides[nMySide].nSector;
nMyBack := BackSector(pSeg, pLine);
nTexture := pLink^.pTextureNow[pSides[nMySide].nMiddle];
nRow := WallLight(pSeg, nMyFront);
nMasked := arWalls[nWall].nMasked;
nSpriteScale := arWalls[nWall].nScale1 + (nX1 - arWalls[nWall].nX1) * arWalls[nWall].nScaleStep;
nBottomClip := arWalls[nWall].nBottomClip;
nTopClip := arWalls[nWall].nTopClip;
IF (pLine^.wFlags AND 16) <> 0 THEN
    dcTexMid := MAX(pSectors[nMyFront].nFloor, pSectors[nMyBack].nFloor) + arnTexHeight[nTexture] - nViewZ;
ELSE
    dcTexMid := MIN(pSectors[nMyFront].nCeiling, pSectors[nMyBack].nCeiling) - nViewZ;
END_IF
dcTexMid := dcTexMid + pSides[nMySide].nOffsetY;
FOR x := nX1 TO nX2 DO
    IF (ariClip[nMasked + x] <> 32767) AND (nSpriteScale > 0) THEN
        IF nFixed <> 0 THEN
            dcMap := nFixed;
        ELSE
            dcMap := arnWallLight[nRow + MIN(nSpriteScale / 4096, 47)];
        END_IF
        nSpriteTop := nCenterYFrac - DoomMul(dcTexMid, nSpriteScale);
        dcStep := 16#FFFFFFFF;
        dcStep := dcStep / DINT_TO_DWORD(nSpriteScale);
        dcX := x;
        nColumn := arnColumn[arnTexFirst[nTexture] + DWORD_TO_DINT(INT_TO_DWORD(ariClip[nMasked + x]) AND DINT_TO_DWORD(arnTexMask[nTexture]))];
        IF nColumn < pLink^.nWadSize THEN // made of several patches: has no holes, DOOM cannot draw it either
            DrawPosts(nColumn - 3);
        END_IF
        ariClip[nMasked + x] := 32767; // done
    END_IF
    nSpriteScale := nSpriteScale + arWalls[nWall].nScaleStep;
END_FOR
''', None),
("method", "DrawWeapon", '''// ---- the weapon in the player's hands, and its flash
METHOD PRIVATE DrawWeapon
VAR_INPUT
    nAt : DINT; // 0 = weapon, 4 = flash
END_VAR
VAR
    nFrame : DINT;
    nTx : DINT;
    nX1 : DINT;
    nX2 : DINT;
    nPatch : DINT;
    nLight : DINT;
    dwFrame : DWORD;
    pPatch : POINTER TO INT;
END_VAR
''', '''IF pLink^.arWeapon[nAt] < 0 THEN
    RETURN;
END_IF
dwFrame := DINT_TO_DWORD(pLink^.arWeapon[nAt + 1]);
nFrame := SpriteFrame(pLink^.arWeapon[nAt], dwFrame);
IF nFrame < 0 THEN
    RETURN;
END_IF
nPatch := arnSprFrame[nFrame];
IF nPatch = 0 THEN
    RETURN;
END_IF
pPatch := ADR(pWad[nPatch]);
nTx := pLink^.arWeapon[nAt + 2] - 10485760 - INT_TO_DINT(pPatch[2]) * 65536;
nX1 := DoomShr(nCenterXFrac + DoomMul(nTx, nWeaponScale), 16);
IF nX1 > nWidth THEN
    RETURN;
END_IF
nTx := nTx + INT_TO_DINT(pPatch[0]) * 65536;
nX2 := DoomShr(nCenterXFrac + DoomMul(nTx, nWeaponScale), 16) - 1;
IF nX2 < 0 THEN
    RETURN;
END_IF
arVisible[128].nMiddle := 6586368 - (pLink^.arWeapon[nAt + 3] - INT_TO_DINT(pPatch[3]) * 65536);
arVisible[128].nX1 := MAX(nX1, 0);
arVisible[128].nX2 := MIN(nX2, nWidth - 1);
arVisible[128].nScale := nWeaponScale;
IF nDetail = 1 THEN
    arVisible[128].nScale := nWeaponScale * 2;
END_IF
IF arxSprMirror[nFrame] THEN
    arVisible[128].nStep := -nWeaponStep;
    arVisible[128].nStart := INT_TO_DINT(pPatch[0]) * 65536 - 1;
ELSE
    arVisible[128].nStep := nWeaponStep;
    arVisible[128].nStart := 0;
END_IF
IF nX1 < 0 THEN
    arVisible[128].nStart := arVisible[128].nStart - arVisible[128].nStep * nX1;
END_IF
arVisible[128].nPatch := nPatch;
IF pLink^.nInvisible <> 0 THEN
    arVisible[128].nMap := -1;
ELSIF nFixed <> 0 THEN
    arVisible[128].nMap := nFixed;
ELSIF (dwFrame AND 16#8000) <> 0 THEN
    arVisible[128].nMap := nColorMap;
ELSE
    nLight := LIMIT(0, DoomShr(pLink^.nViewLight, 4) + nExtraLight, 15) * 48;
    arVisible[128].nMap := arnWallLight[nLight + 47];
END_IF
nBottomClip := CLIP_HEIGHT;
nTopClip := CLIP_NONE;
DrawSprite(128);
''', None),
("fb", "FB_DoomSaves", '''// Saved games: doomsav0.dsg to doomsav5.dsg, in the folder of the WAD.
// The order is that of id Software's p_saveg.c (GPL version 2). Every record has
// one method that both writes and reads it, so the two can never differ.
// Behind DOOM's own data are 5 numbers more: only a whole, undamaged file
// that belongs to this WAD is loaded.
FUNCTION_BLOCK FB_DoomSaves
VAR CONSTANT
    FILE_VERSION : DINT := 1146048564; // changes when the order in the file changes
    NAME_LENGTH : DINT := 24;
END_VAR
VAR
    xWriting : BOOL; // TRUE = from the game to the memory block, FALSE = back
    xFailed : BOOL; // the block is too small, or it ends too early
    pData : POINTER TO BYTE;
    nPos : DINT;
    nSize : DINT; // where the block ends
    nSlot : DINT; // the game to load
    arName : ARRAY[0..23] OF BYTE; // the name for the game to save
END_VAR
''', '''
''', None),
("method", "ReadNames", '''// ---- the names of the saved games, for the menu
METHOD ReadNames
VAR
    i : DINT;
    j : DINT;
    nGot : DINT;
    hFile : POINTER TO BYTE;
    udiResult : UDINT;
    arRead : ARRAY[0..23] OF BYTE;
    sName : STRING(80);
END_VAR
''', '''FOR i := 0 TO 5 DO
    nGot := 0;
    udiResult := 1;
    sName := FileName(i);
    hFile := SysFileOpen(sName, ACCESS_MODE.AM_READ, ADR(udiResult));
    IF udiResult = 0 THEN
        nGot := TO_DINT(SysFileRead(hFile, ADR(arRead), DINT_TO_UDINT(NAME_LENGTH), ADR(udiResult)));
        udiResult := SysFileClose(hFile);
    END_IF
    GVL_Doom.stLink.arnSaveUsed[i] := BOOL_TO_DINT(nGot = NAME_LENGTH);
    FOR j := 0 TO NAME_LENGTH - 1 DO
        IF nGot <> NAME_LENGTH OR_ELSE j = NAME_LENGTH - 1 OR_ELSE arRead[j] < 32 OR_ELSE arRead[j] > 126 THEN
            GVL_Doom.stLink.arSaveNames[i * 24 + j] := 0;
        ELSE
            GVL_Doom.stLink.arSaveNames[i * 24 + j] := arRead[j];
        END_IF
    END_FOR
END_FOR
''', None),
("method", "FileName", '''METHOD PRIVATE FileName : STRING(80)
VAR_INPUT
    nPlace : DINT;
END_VAR
VAR
    sName : STRING(12) := 'doomsav0.dsg';
END_VAR
''', '''sName[7] := DINT_TO_BYTE(48 + nPlace);
FileName := CONCAT(GVL_Doom.sFolder, sName);
''', "STRING"),
("method", "G_LoadGame", '''// ---- the menu: load this game at the next step
METHOD G_LoadGame
VAR_INPUT
    slot : DINT;
END_VAR
''', '''nSlot := LIMIT(0, slot, 5);
GVL_Doom.gameaction := GVL_DoomC.GA_LOADGAME;
''', None),
("method", "G_SaveGame", '''// ---- the menu: save the game here at the next step
METHOD G_SaveGame
VAR_INPUT
    slot : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.savegameslot := LIMIT(0, slot, 5);
FOR i := 0 TO NAME_LENGTH - 1 DO
    arName[i] := GVL_Doom.stLink.arSaveNames[GVL_Doom.savegameslot * 24 + i];
END_FOR
GVL_Doom.xSendsave := TRUE;
''', None),
("method", "G_DoSaveGame", '''// ---- write the game to its file
METHOD G_DoSaveGame
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
xWriting := TRUE;
xFailed := FALSE;
pData := GVL_Doom.pSaveRoom;
nPos := 0;
nSize := GVL_Doom.nSaveRoom;
// The display knows which lines were seen
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    IF (GVL_Doom.stLink.pLineInfo[i] AND 1) <> 0 THEN
        GVL_Doom.lines[i].flags := GVL_Doom.lines[i].flags OR GVL_DoomC.ML_MAPPED;
    END_IF
END_FOR
Header();
Players();
World();
ArchiveThinkers();
ArchiveSpecials();
Mark(29);
Last();
IF NOT xFailed AND_THEN WriteFile() THEN
    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'game saved.';
ELSE
    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'the game could not be saved!';
END_IF
ReadNames();
''', None),
("method", "G_DoLoadGame", '''// ---- go on with a saved game
METHOD G_DoLoadGame
VAR
    i : DINT;
    nTime : DINT;
END_VAR
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
xWriting := FALSE;
xFailed := FALSE;
pData := GVL_Doom.pSaveRoom;
IF NOT ReadFile() THEN
    GVL_Doom.arPlayers[GVL_Doom.consoleplayer].message := 'this saved game cannot be loaded!';
    RETURN;
END_IF
nPos := 0;
Header();
nTime := GVL_Doom.leveltime;
// load a base level
GVL_Doom.fbGame.G_InitNew(GVL_Doom.gameskill, GVL_Doom.gameepisode, GVL_Doom.gamemap);
GVL_Doom.leveltime := nTime;
IF GVL_Doom.sError <> '' THEN
    RETURN;
END_IF
Players();
World();
UnArchiveThinkers();
UnArchiveSpecials();
IF xFailed OR_ELSE GVL_Doom.arPlayers[GVL_Doom.consoleplayer].mo = 0 THEN
    GVL_Doom.sError := 'Bad savegame';
    RETURN;
END_IF
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    GVL_Doom.stLink.pLineInfo[i] := BOOL_TO_BYTE((GVL_Doom.lines[i].flags AND GVL_DoomC.ML_MAPPED) <> 0);
END_FOR
''', None),
("method", "WriteFile", '''// ---- first to a second file: when that fails, the old game is still there
METHOD PRIVATE WriteFile : BOOL
VAR
    hFile : POINTER TO BYTE;
    udiResult : UDINT;
    nDone : DINT;
    sNew : STRING(80);
    sName : STRING(80);
END_VAR
''', '''WriteFile := FALSE;
sNew := CONCAT(GVL_Doom.sFolder, 'doomsav.tmp');
sName := FileName(GVL_Doom.savegameslot);
udiResult := 1;
hFile := SysFileOpen(sNew, ACCESS_MODE.AM_WRITE, ADR(udiResult));
IF udiResult <> 0 THEN
    RETURN;
END_IF
nDone := TO_DINT(SysFileWrite(hFile, pData, DINT_TO_UDINT(nPos), ADR(udiResult)));
udiResult := SysFileClose(hFile);
IF nDone <> nPos OR_ELSE udiResult <> 0 THEN
    udiResult := SysFileDelete(sNew);
    RETURN;
END_IF
udiResult := SysFileRename(sNew, sName);
IF udiResult <> 0 THEN
    // Some systems do not replace a file that exists
    udiResult := SysFileDelete(sName);
    udiResult := SysFileRename(sNew, sName);
END_IF
WriteFile := udiResult = 0;
''', "BOOL"),
("method", "ReadFile", '''// ---- the whole file to memory. FALSE = not there, damaged, or of another WAD
METHOD PRIVATE ReadFile : BOOL
VAR
    hFile : POINTER TO BYTE;
    udiResult : UDINT;
    pLast : POINTER TO DWORD;
    dwFirst : DWORD;
    dwSecond : DWORD;
    sName : STRING(80);
END_VAR
''', '''ReadFile := FALSE;
sName := FileName(nSlot);
udiResult := 1;
hFile := SysFileOpen(sName, ACCESS_MODE.AM_READ, ADR(udiResult));
IF udiResult <> 0 THEN
    RETURN;
END_IF
nSize := TO_DINT(SysFileRead(hFile, pData, DINT_TO_UDINT(GVL_Doom.nSaveRoom), ADR(udiResult)));
udiResult := SysFileClose(hFile);
IF nSize < 400 OR_ELSE nSize MOD 4 <> 0 THEN
    RETURN;
END_IF
nSize := nSize - 20;
pLast := ADR(pData[nSize]);
Sums(nSize + 12, ADR(dwFirst), ADR(dwSecond));
ReadFile := (DWORD_TO_DINT(pLast[0]) = FILE_VERSION) AND (DWORD_TO_DINT(pLast[1]) = GVL_Doom.stLink.nWadSize) AND (DWORD_TO_DINT(pLast[2]) = GVL_Doom.stLink.nLumps) AND (pLast[3] = dwFirst) AND (pLast[4] = dwSecond);
''', "BOOL"),
("method", "Last", '''// ---- the 5 numbers at the end
METHOD PRIVATE Last
VAR
    n : DINT;
    dwFirst : DWORD;
    dwSecond : DWORD;
END_VAR
''', '''Pad();
n := FILE_VERSION;
Number(ADR(n));
n := GVL_Doom.stLink.nWadSize;
Number(ADR(n));
n := GVL_Doom.stLink.nLumps;
Number(ADR(n));
Sums(nPos, ADR(dwFirst), ADR(dwSecond));
Number(ADR(dwFirst));
Number(ADR(dwSecond));
''', None),
("method", "Sums", '''// ---- two sums over the first nBytes. They change when one byte changes or moves
METHOD PRIVATE Sums
VAR_INPUT
    nBytes : DINT;
    pFirst : POINTER TO DWORD;
    pSecond : POINTER TO DWORD;
END_VAR
VAR
    i : DINT;
    lwFirst : LWORD;
    lwSecond : LWORD;
END_VAR
''', '''lwFirst := 1;
lwSecond := 0;
FOR i := 0 TO nBytes - 1 DO
    lwFirst := lwFirst + BYTE_TO_LWORD(pData[i]);
    lwSecond := lwSecond + lwFirst;
END_FOR
pFirst^ := LWORD_TO_DWORD(lwFirst AND 16#FFFFFFFF);
pSecond^ := LWORD_TO_DWORD(lwSecond AND 16#FFFFFFFF);
''', None),
("method", "Room", '''// ---- is there room for nBytes?
METHOD PRIVATE Room : BOOL
VAR_INPUT
    nBytes : DINT;
END_VAR
''', '''IF nPos + nBytes > nSize THEN
    xFailed := TRUE;
END_IF
Room := NOT xFailed;
''', "BOOL"),
("method", "Number", '''// ---- 4 bytes
METHOD PRIVATE Number
VAR_INPUT
    pNumber : POINTER TO DINT;
END_VAR
VAR
    pBytes : POINTER TO BYTE;
    i : DINT;
END_VAR
''', '''IF NOT Room(4) THEN
    RETURN;
END_IF
pBytes := ADR(pNumber^);
FOR i := 0 TO 3 DO
    IF xWriting THEN
        pData[nPos + i] := pBytes[i];
    ELSE
        pBytes[i] := pData[nPos + i];
    END_IF
END_FOR
nPos := nPos + 4;
''', None),
("method", "Short", '''// ---- 2 bytes
METHOD PRIVATE Short
VAR_INPUT
    pNumber : POINTER TO INT;
END_VAR
VAR
    pBytes : POINTER TO BYTE;
END_VAR
''', '''IF NOT Room(2) THEN
    RETURN;
END_IF
pBytes := ADR(pNumber^);
IF xWriting THEN
    pData[nPos] := pBytes[0];
    pData[nPos + 1] := pBytes[1];
ELSE
    pBytes[0] := pData[nPos];
    pBytes[1] := pData[nPos + 1];
END_IF
nPos := nPos + 2;
''', None),
("method", "Units", '''// ---- a height or offset in whole map units, 2 bytes
METHOD PRIVATE Units
VAR_INPUT
    pNumber : POINTER TO DINT;
END_VAR
VAR
    iUnits : INT;
END_VAR
''', '''iUnits := DINT_TO_INT(DoomShr(pNumber^, 16));
Short(ADR(iUnits));
IF NOT xWriting THEN
    pNumber^ := INT_TO_DINT(iUnits) * 65536;
END_IF
''', None),
("method", "Flag", '''// ---- TRUE or FALSE, 4 bytes
METHOD PRIVATE Flag
VAR_INPUT
    pFlag : POINTER TO BOOL;
END_VAR
VAR
    n : DINT;
END_VAR
''', '''n := BOOL_TO_DINT(pFlag^);
Number(ADR(n));
pFlag^ := n <> 0;
''', None),
("method", "Skip", '''// ---- bytes that mean nothing here, like the pointers of the original
METHOD PRIVATE Skip
VAR_INPUT
    nBytes : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''IF NOT Room(nBytes) THEN
    RETURN;
END_IF
IF xWriting THEN
    FOR i := 0 TO nBytes - 1 DO
        pData[nPos + i] := 0;
    END_FOR
END_IF
nPos := nPos + nBytes;
''', None),
("method", "Pad", '''// ---- every record starts at a multiple of 4
METHOD PRIVATE Pad
''', '''Skip((4 - nPos MOD 4) MOD 4);
''', None),
("method", "Mark", '''// ---- one byte: what comes next
METHOD PRIVATE Mark
VAR_INPUT
    nMark : DINT;
END_VAR
''', '''IF Room(1) THEN
    pData[nPos] := DINT_TO_BYTE(nMark);
    nPos := nPos + 1;
END_IF
''', None),
("method", "NextMark", '''// ---- the next byte, -1 = there is none
METHOD PRIVATE NextMark : DINT
''', '''NextMark := -1;
IF Room(1) THEN
    NextMark := BYTE_TO_DINT(pData[nPos]);
    nPos := nPos + 1;
END_IF
''', "DINT"),
("method", "State", '''// ---- the picture of an animation, as its number. 0 = none
METHOD PRIVATE State
VAR_INPUT
    pState : POINTER TO POINTER TO state_t;
END_VAR
VAR
    n : DINT;
END_VAR
''', '''n := 0;
IF xWriting AND_THEN pState^ <> 0 THEN
    n := pState^^.nIndex;
END_IF
Number(ADR(n));
IF NOT xWriting THEN
    pState^ := 0;
    IF n > 0 AND_THEN n < GVL_DoomC.NUMSTATES THEN
        pState^ := ADR(GVL_Doom.arStates[n]);
    END_IF
END_IF
''', None),
("method", "Sector", '''// ---- a room, as its number
METHOD PRIVATE Sector
VAR_INPUT
    pSector : POINTER TO POINTER TO sector_t;
END_VAR
VAR
    n : DINT;
END_VAR
''', '''n := 0;
IF xWriting THEN
    n := pSector^^.nIndex;
END_IF
Number(ADR(n));
IF NOT xWriting THEN
    IF n < 0 OR_ELSE n >= GVL_Doom.numsectors THEN
        xFailed := TRUE;
        n := 0;
    END_IF
    pSector^ := ADR(GVL_Doom.sectors[n]);
END_IF
''', None),
("method", "Header", '''// ---- name, version, skill, level and time
METHOD PRIVATE Header
VAR
    i : DINT;
    sVersion : STRING(15);
END_VAR
''', '''IF xWriting THEN
    FOR i := 0 TO NAME_LENGTH - 1 DO
        Mark(BYTE_TO_DINT(arName[i]));
    END_FOR
    sVersion := 'version 109';
    FOR i := 0 TO 15 DO
        Mark(BYTE_TO_DINT(sVersion[i]));
    END_FOR
    Mark(GVL_Doom.gameskill);
    Mark(GVL_Doom.gameepisode);
    Mark(GVL_Doom.gamemap);
    FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
        Mark(BOOL_TO_DINT(GVL_Doom.arxPlayeringame[i]));
    END_FOR
    Mark(GVL_Doom.leveltime / 65536 MOD 256);
    Mark(GVL_Doom.leveltime / 256 MOD 256);
    Mark(GVL_Doom.leveltime MOD 256);
ELSE
    Skip(NAME_LENGTH + 16);
    GVL_Doom.gameskill := NextMark();
    GVL_Doom.gameepisode := NextMark();
    GVL_Doom.gamemap := NextMark();
    FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
        GVL_Doom.arxPlayeringame[i] := NextMark() > 0;
    END_FOR
    GVL_Doom.leveltime := NextMark() * 65536;
    GVL_Doom.leveltime := GVL_Doom.leveltime + NextMark() * 256;
    GVL_Doom.leveltime := GVL_Doom.leveltime + NextMark();
END_IF
''', None),
("method", "Players", '''METHOD PRIVATE Players
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] THEN
        Pad();
        Player(ADR(GVL_Doom.arPlayers[i]));
    END_IF
END_FOR
''', None),
("method", "Player", '''METHOD PRIVATE Player
VAR_INPUT
    p : POINTER TO player_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''Skip(4);
Number(ADR(p^.playerstate));
Skip(8); // the keys of the last step
Number(ADR(p^.viewz));
Number(ADR(p^.viewheight));
Number(ADR(p^.deltaviewheight));
Number(ADR(p^.bob));
Number(ADR(p^.health));
Number(ADR(p^.armorpoints));
Number(ADR(p^.armortype));
FOR i := 0 TO 5 DO
    Number(ADR(p^.arPowers[i]));
END_FOR
FOR i := 0 TO 5 DO
    Flag(ADR(p^.arxCards[i]));
END_FOR
Flag(ADR(p^.xBackpack));
FOR i := 0 TO 3 DO
    Number(ADR(p^.arFrags[i]));
END_FOR
Number(ADR(p^.readyweapon));
Number(ADR(p^.pendingweapon));
FOR i := 0 TO 8 DO
    Flag(ADR(p^.arxWeaponowned[i]));
END_FOR
FOR i := 0 TO 3 DO
    Number(ADR(p^.arAmmo[i]));
END_FOR
FOR i := 0 TO 3 DO
    Number(ADR(p^.arMaxammo[i]));
END_FOR
Number(ADR(p^.attackdown));
Number(ADR(p^.usedown));
Number(ADR(p^.cheats));
Number(ADR(p^.refire));
Number(ADR(p^.killcount));
Number(ADR(p^.itemcount));
Number(ADR(p^.secretcount));
Skip(4);
Number(ADR(p^.damagecount));
Number(ADR(p^.bonuscount));
Skip(4);
Number(ADR(p^.extralight));
Number(ADR(p^.fixedcolormap));
Number(ADR(p^.colormap));
FOR i := 0 TO 1 DO
    State(ADR(p^.arPsprites[i].state));
    Number(ADR(p^.arPsprites[i].tics));
    Number(ADR(p^.arPsprites[i].sx));
    Number(ADR(p^.arPsprites[i].sy));
END_FOR
Flag(ADR(p^.xDidsecret));
IF NOT xWriting THEN
    p^.mo := 0; // comes with the things
    p^.message := '';
    p^.attacker := 0;
END_IF
''', None),
("method", "World", '''// ---- the rooms and walls: all that can change in a level
METHOD PRIVATE World
VAR
    i : DINT;
    j : DINT;
    pSector : POINTER TO sector_t;
    pLine : POINTER TO line_t;
    pSide : POINTER TO side_t;
    iFlags : INT;
END_VAR
''', '''FOR i := 0 TO GVL_Doom.numsectors - 1 DO
    pSector := ADR(GVL_Doom.sectors[i]);
    Units(ADR(pSector^.floorheight));
    Units(ADR(pSector^.ceilingheight));
    Short(ADR(pSector^.floorpic));
    Short(ADR(pSector^.ceilingpic));
    Short(ADR(pSector^.lightlevel));
    Short(ADR(pSector^.special));
    Short(ADR(pSector^.tag));
    IF NOT xWriting THEN
        pSector^.specialdata := 0;
        pSector^.soundtarget := 0;
    END_IF
END_FOR
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    pLine := ADR(GVL_Doom.lines[i]);
    iFlags := DWORD_TO_INT(pLine^.flags);
    Short(ADR(iFlags));
    IF NOT xWriting THEN
        pLine^.flags := INT_TO_DWORD(iFlags);
    END_IF
    Short(ADR(pLine^.special));
    Short(ADR(pLine^.tag));
    FOR j := 0 TO 1 DO
        IF pLine^.arSidenum[j] <> -1 THEN
            pSide := ADR(GVL_Doom.sides[INT_TO_DINT(pLine^.arSidenum[j])]);
            Units(ADR(pSide^.textureoffset));
            Units(ADR(pSide^.rowoffset));
            Short(ADR(pSide^.toptexture));
            Short(ADR(pSide^.bottomtexture));
            Short(ADR(pSide^.midtexture));
        END_IF
    END_FOR
END_FOR
''', None),
("method", "Thinker", '''// ---- the start of everything that moves: which function moves it
METHOD PRIVATE Thinker
VAR_INPUT
    p : POINTER TO thinker_t;
END_VAR
''', '''Skip(8);
Number(ADR(p^.func));
''', None),
("method", "Thing", '''// ---- one monster, item or shot
METHOD PRIVATE Thing
VAR_INPUT
    p : POINTER TO mobj_t;
END_VAR
VAR
    n : DINT;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Number(ADR(p^.x));
Number(ADR(p^.y));
Number(ADR(p^.z));
Skip(8);
Number(ADR(p^.angle));
Number(ADR(p^.sprite));
Number(ADR(p^.frame));
Skip(12);
Number(ADR(p^.floorz));
Number(ADR(p^.ceilingz));
Number(ADR(p^.radius));
Number(ADR(p^.height));
Number(ADR(p^.momx));
Number(ADR(p^.momy));
Number(ADR(p^.momz));
Skip(4);
Number(ADR(p^.kind));
Skip(4);
Number(ADR(p^.tics));
State(ADR(p^.state));
Number(ADR(p^.flags));
Number(ADR(p^.health));
Number(ADR(p^.movedir));
Number(ADR(p^.movecount));
Skip(4); // like in the original, a monster forgets its target
Number(ADR(p^.reactiontime));
Number(ADR(p^.threshold));
n := 0;
IF xWriting AND_THEN p^.player <> 0 THEN
    n := p^.player^.nIndex + 1;
END_IF
Number(ADR(n));
IF NOT xWriting AND_THEN n > 0 AND_THEN n <= GVL_DoomC.MAXPLAYERS THEN
    p^.player := ADR(GVL_Doom.arPlayers[n - 1]);
    p^.player^.mo := p;
END_IF
Number(ADR(p^.lastlook));
Short(ADR(p^.spawnpoint.x));
Short(ADR(p^.spawnpoint.y));
Short(ADR(p^.spawnpoint.angle));
Short(ADR(p^.spawnpoint.kind));
Short(ADR(p^.spawnpoint.options));
Skip(4);
''', None),
("method", "ArchiveThinkers", '''METHOD PRIVATE ArchiveThinkers
VAR
    th : POINTER TO thinker_t;
END_VAR
''', '''th := GVL_Doom.thinkercap.next;
WHILE th <> ADR(GVL_Doom.thinkercap) DO
    IF th^.func = GVL_DoomC.F_P_MOBJ_THINKER THEN
        Mark(1);
        Pad();
        Thing(ADR(th^));
    END_IF
    th := th^.next;
END_WHILE
Mark(0);
''', None),
("method", "UnArchiveThinkers", '''METHOD PRIVATE UnArchiveThinkers
VAR
    th : POINTER TO thinker_t;
    mobj : POINTER TO mobj_t;
END_VAR
''', '''// remove everything that came with the level
th := GVL_Doom.thinkercap.next;
WHILE th <> ADR(GVL_Doom.thinkercap) DO
    IF th^.func = GVL_DoomC.F_P_MOBJ_THINKER THEN
        GVL_Doom.fbThings.P_RemoveMobj(ADR(th^));
    END_IF
    th := th^.next;
END_WHILE
GVL_Doom.fbThinkers.P_InitThinkers();
// read in saved thinkers
WHILE NextMark() = 1 DO
    Pad();
    GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(mobj_t)));
    mobj := ADR(GVL_Doom.pTaken^);
    Thing(mobj);
    IF xFailed OR_ELSE mobj^.kind < 0 OR_ELSE mobj^.kind >= GVL_DoomC.NUMMOBJTYPES THEN
        xFailed := TRUE;
        RETURN;
    END_IF
    mobj^.info := ADR(GVL_Doom.arMobjinfo[mobj^.kind]);
    GVL_Doom.fbGeometry.P_SetThingPosition(mobj);
    mobj^.floorz := mobj^.subsector^.sector^.floorheight;
    mobj^.ceilingz := mobj^.subsector^.sector^.ceilingheight;
    GVL_Doom.fbThinkers.P_AddThinker(ADR(mobj^.thinker));
END_WHILE
''', None),
("method", "Ceiling", '''METHOD PRIVATE Ceiling
VAR_INPUT
    p : POINTER TO ceiling_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Number(ADR(p^.kind));
Sector(ADR(p^.sector));
Number(ADR(p^.bottomheight));
Number(ADR(p^.topheight));
Number(ADR(p^.speed));
Flag(ADR(p^.xCrush));
Number(ADR(p^.direction));
Number(ADR(p^.tag));
Number(ADR(p^.olddirection));
''', None),
("method", "Door", '''METHOD PRIVATE Door
VAR_INPUT
    p : POINTER TO vldoor_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Number(ADR(p^.kind));
Sector(ADR(p^.sector));
Number(ADR(p^.topheight));
Number(ADR(p^.speed));
Number(ADR(p^.direction));
Number(ADR(p^.topwait));
Number(ADR(p^.topcountdown));
''', None),
("method", "Floor", '''METHOD PRIVATE Floor
VAR_INPUT
    p : POINTER TO floormove_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Number(ADR(p^.kind));
Flag(ADR(p^.xCrush));
Sector(ADR(p^.sector));
Number(ADR(p^.direction));
Number(ADR(p^.newspecial));
Short(ADR(p^.texture));
Number(ADR(p^.floordestheight));
Number(ADR(p^.speed));
''', None),
("method", "Lift", '''METHOD PRIVATE Lift
VAR_INPUT
    p : POINTER TO plat_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Sector(ADR(p^.sector));
Number(ADR(p^.speed));
Number(ADR(p^.low));
Number(ADR(p^.high));
Number(ADR(p^.wait));
Number(ADR(p^.count));
Number(ADR(p^.status));
Number(ADR(p^.oldstatus));
Flag(ADR(p^.xCrush));
Number(ADR(p^.tag));
Number(ADR(p^.kind));
''', None),
("method", "Flash", '''METHOD PRIVATE Flash
VAR_INPUT
    p : POINTER TO lightflash_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Sector(ADR(p^.sector));
Number(ADR(p^.count));
Number(ADR(p^.maxlight));
Number(ADR(p^.minlight));
Number(ADR(p^.maxtime));
Number(ADR(p^.mintime));
''', None),
("method", "Strobe", '''METHOD PRIVATE Strobe
VAR_INPUT
    p : POINTER TO strobe_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Sector(ADR(p^.sector));
Number(ADR(p^.count));
Number(ADR(p^.minlight));
Number(ADR(p^.maxlight));
Number(ADR(p^.darktime));
Number(ADR(p^.brighttime));
''', None),
("method", "Glow", '''METHOD PRIVATE Glow
VAR_INPUT
    p : POINTER TO glow_t;
END_VAR
''', '''Thinker(ADR(p^.thinker));
Sector(ADR(p^.sector));
Number(ADR(p^.minlight));
Number(ADR(p^.maxlight));
Number(ADR(p^.direction));
''', None),
("method", "ArchiveSpecials", '''// ---- doors, lifts, lights: what is moving now
METHOD PRIVATE ArchiveSpecials
VAR
    th : POINTER TO thinker_t;
    i : DINT;
    nMark : DINT;
END_VAR
''', '''th := GVL_Doom.thinkercap.next;
WHILE th <> ADR(GVL_Doom.thinkercap) DO
    nMark := -1;
    IF th^.func = 0 THEN
        // a ceiling that was stopped
        FOR i := 0 TO GVL_DoomC.MAXCEILINGS - 1 DO
            IF GVL_Doom.arActiveceilings[i] = ADR(th^) THEN
                nMark := 0;
            END_IF
        END_FOR
    ELSIF th^.func = GVL_DoomC.F_T_MOVE_CEILING THEN
        nMark := 0;
    ELSIF th^.func = GVL_DoomC.F_T_VERTICAL_DOOR THEN
        nMark := 1;
    ELSIF th^.func = GVL_DoomC.F_T_MOVE_FLOOR THEN
        nMark := 2;
    ELSIF th^.func = GVL_DoomC.F_T_PLAT_RAISE THEN
        nMark := 3;
    ELSIF th^.func = GVL_DoomC.F_T_LIGHT_FLASH THEN
        nMark := 4;
    ELSIF th^.func = GVL_DoomC.F_T_STROBE_FLASH THEN
        nMark := 5;
    ELSIF th^.func = GVL_DoomC.F_T_GLOW THEN
        nMark := 6;
    END_IF
    IF nMark >= 0 THEN
        Mark(nMark);
        Pad();
        Special(nMark, th);
    END_IF
    th := th^.next;
END_WHILE
Mark(7);
''', None),
("method", "Special", '''METHOD PRIVATE Special
VAR_INPUT
    nMark : DINT;
    th : POINTER TO thinker_t;
END_VAR
''', '''CASE nMark OF
    0:
        Ceiling(ADR(th^));
    1:
        Door(ADR(th^));
    2:
        Floor(ADR(th^));
    3:
        Lift(ADR(th^));
    4:
        Flash(ADR(th^));
    5:
        Strobe(ADR(th^));
    6:
        Glow(ADR(th^));
END_CASE
''', None),
("method", "UnArchiveSpecials", '''METHOD PRIVATE UnArchiveSpecials
VAR
    nMark : DINT;
    nBytes : DINT;
    th : POINTER TO thinker_t;
    pCeiling : POINTER TO ceiling_t;
    pDoor : POINTER TO vldoor_t;
    pFloor : POINTER TO floormove_t;
    pLift : POINTER TO plat_t;
END_VAR
''', '''nMark := NextMark();
WHILE nMark >= 0 AND_THEN nMark < 7 DO
    Pad();
    CASE nMark OF
        0:
            nBytes := TO_DINT(SIZEOF(ceiling_t));
        1:
            nBytes := TO_DINT(SIZEOF(vldoor_t));
        2:
            nBytes := TO_DINT(SIZEOF(floormove_t));
        3:
            nBytes := TO_DINT(SIZEOF(plat_t));
        4:
            nBytes := TO_DINT(SIZEOF(lightflash_t));
        5:
            nBytes := TO_DINT(SIZEOF(strobe_t));
        6:
            nBytes := TO_DINT(SIZEOF(glow_t));
    END_CASE
    GVL_Doom.fbMemory.TakeThinker(nBytes);
    th := ADR(GVL_Doom.pTaken^);
    Special(nMark, th);
    IF xFailed THEN
        RETURN;
    END_IF
    GVL_Doom.fbThinkers.P_AddThinker(th);
    CASE nMark OF
        0:
            pCeiling := ADR(th^);
            pCeiling^.sector^.specialdata := ADR(th^);
            GVL_Doom.fbCeilings.P_AddActiveCeiling(pCeiling);
        1:
            pDoor := ADR(th^);
            pDoor^.sector^.specialdata := ADR(th^);
        2:
            pFloor := ADR(th^);
            pFloor^.sector^.specialdata := ADR(th^);
        3:
            pLift := ADR(th^);
            pLift^.sector^.specialdata := ADR(th^);
            GVL_Doom.fbLifts.P_AddActivePlat(pLift);
    END_CASE
    nMark := NextMark();
END_WHILE
IF nMark <> 7 THEN
    xFailed := TRUE;
END_IF
''', None),
("fb", "FB_DoomScore", '''// The score after a level, and the map with the next one.
// Translated from id Software's wi_stuff.c (GPL version 2).
FUNCTION_BLOCK FB_DoomScore
VAR
    pLink : POINTER TO ST_DoomLink;
    pDraw : POINTER TO FB_DoomDraw;
    nScores : DINT;
    nPart : DINT; // 0 = count, 1 = show the next level, 2 = done
    nStep : DINT; // 2 = kills, 4 = items, 6 = secrets, 8 = time, 10 = ready, odd = short break
    nWait : DINT;
    nTics : DINT;
    xFaster : BOOL;
    xPointer : BOOL;
    nKills : DINT;
    nItems : DINT;
    nSecrets : DINT;
    nTime : DINT;
    nPar : DINT;
    // ---- moving parts of the background
    arnFirst : ARRAY[0..3] OF DINT := [0, 10, 19, 25]; // per episode
    arnMoveX : ARRAY[0..24] OF DINT := [
        224, 184, 112, 72, 88, 64, 192, 136, 80, 64,
        128, 128, 128, 128, 128, 128, 128, 192, 128,
        104, 40, 160, 104, 120, 40];
    arnMoveY : ARRAY[0..24] OF DINT := [
        104, 160, 136, 112, 96, 48, 40, 16, 16, 24,
        136, 136, 136, 136, 136, 136, 136, 144, 136,
        168, 136, 96, 80, 32, 0];
    arnPicture : ARRAY[0..24] OF DINT; // -1 = none
    arnNext : ARRAY[0..24] OF DINT; // when it changes
    // ---- places of the levels
    arnPlaceX : ARRAY[0..26] OF DINT := [
        185, 148, 69, 209, 116, 166, 71, 135, 71,
        254, 97, 188, 128, 214, 133, 208, 148, 235,
        156, 48, 174, 265, 130, 279, 198, 140, 281];
    arnPlaceY : ARRAY[0..26] OF DINT := [
        164, 143, 122, 102, 89, 55, 56, 29, 24,
        25, 50, 64, 78, 92, 130, 136, 140, 158,
        168, 154, 95, 75, 48, 23, 48, 25, 136];
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- once
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
    pDrawer : POINTER TO FB_DoomDraw;
END_VAR
''', '''pLink := pShared;
pDraw := pDrawer;
''', None),
("method", "HasMap", '''// ---- is there a map with moving parts? Not in DOOM 2 and episode 4
METHOD PRIVATE HasMap : BOOL
''', '''HasMap := (pLink^.nMode <> 2) AND (pLink^.nScoreEpisode < 3);
''', "BOOL"),
("method", "StartMoving", '''METHOD PRIVATE StartMoving
VAR
    i : DINT;
    nPeriod : DINT;
END_VAR
''', '''IF NOT HasMap() THEN
    RETURN;
END_IF
FOR i := arnFirst[pLink^.nScoreEpisode] TO arnFirst[pLink^.nScoreEpisode + 1] - 1 DO
    arnPicture[i] := -1;
    arnNext[i] := nTics + 1;
    IF pLink^.nScoreEpisode <> 1 THEN
        nPeriod := 11;
        IF i = 24 THEN
            nPeriod := 8;
        END_IF
        arnNext[i] := arnNext[i] + DoomRandom(pLink) MOD nPeriod;
    END_IF
END_FOR
''', None),
("method", "MoveParts", '''METHOD PRIVATE MoveParts
VAR
    i : DINT;
    nLevel : DINT;
END_VAR
''', '''IF NOT HasMap() THEN
    RETURN;
END_IF
FOR i := arnFirst[pLink^.nScoreEpisode] TO arnFirst[pLink^.nScoreEpisode + 1] - 1 DO
    IF nTics = arnNext[i] THEN
        IF pLink^.nScoreEpisode <> 1 THEN
            arnPicture[i] := (arnPicture[i] + 1) MOD 3;
            arnNext[i] := nTics + 11;
            IF i = 24 THEN
                arnNext[i] := nTics + 8;
            END_IF
        ELSE
            // Episode 2: the tower grows from level to level
            nLevel := MIN(i - 9, 8);
            IF (nLevel = pLink^.nNext) AND NOT ((nPart = 0) AND (i = 17)) THEN
                arnPicture[i] := arnPicture[i] + 1;
                IF i = 17 THEN
                    arnPicture[i] := MIN(arnPicture[i], 2);
                ELSE
                    arnPicture[i] := 0;
                END_IF
                arnNext[i] := nTics + 11;
            END_IF
        END_IF
    END_IF
END_FOR
''', None),
("method", "Tick", '''// ---- after every step of the game
METHOD Tick
''', '''IF nScores <> pLink^.nScores THEN
    nScores := pLink^.nScores;
    nPart := 0;
    nStep := 1;
    nWait := 35;
    nTics := 0;
    xFaster := FALSE;
    nKills := -1;
    nItems := -1;
    nSecrets := -1;
    nTime := -1;
    nPar := -1;
    StartMoving();
END_IF
nTics := nTics + 1;
IF pLink^.nPressed <> 0 THEN
    xFaster := TRUE;
END_IF
MoveParts();
CASE nPart OF
    0:
        Count();
    1:
        nWait := nWait - 1;
        IF (nWait = 0) OR xFaster THEN
            Finish();
        ELSE
            xPointer := nWait MOD 32 < 20;
        END_IF
    2:
        nWait := nWait - 1;
        IF nWait = 0 THEN
            pLink^.nCommand := 6;
        END_IF
END_CASE
''', None),
("method", "Finish", '''METHOD PRIVATE Finish
''', '''nPart := 2;
xFaster := FALSE;
nWait := 10;
''', None),
("method", "Count", '''// ---- one step of counting
METHOD PRIVATE Count
VAR
    nMaxKills : DINT;
    nMaxItems : DINT;
    nMaxSecrets : DINT;
END_VAR
''', '''nMaxKills := pLink^.nKills * 100 / pLink^.nMaxKills;
nMaxItems := pLink^.nItems * 100 / pLink^.nMaxItems;
nMaxSecrets := pLink^.nSecrets * 100 / pLink^.nMaxSecrets;
IF xFaster AND (nStep <> 10) THEN
    xFaster := FALSE;
    nKills := nMaxKills;
    nItems := nMaxItems;
    nSecrets := nMaxSecrets;
    nTime := pLink^.nTime;
    nPar := pLink^.nPar;
    nStep := 10;
    GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BAREXP);
END_IF
CASE nStep OF
    2:
        IF nTics MOD 4 = 0 THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PISTOL);
        END_IF
        nKills := MIN(nKills + 2, nMaxKills);
        IF nKills = nMaxKills THEN
            nStep := 3;
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BAREXP);
        END_IF
    4:
        IF nTics MOD 4 = 0 THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PISTOL);
        END_IF
        nItems := MIN(nItems + 2, nMaxItems);
        IF nItems = nMaxItems THEN
            nStep := 5;
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BAREXP);
        END_IF
    6:
        IF nTics MOD 4 = 0 THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PISTOL);
        END_IF
        nSecrets := MIN(nSecrets + 2, nMaxSecrets);
        IF nSecrets = nMaxSecrets THEN
            nStep := 7;
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BAREXP);
        END_IF
    8:
        IF nTics MOD 4 = 0 THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_PISTOL);
        END_IF
        nTime := MIN(nTime + 3, pLink^.nTime);
        nPar := MIN(nPar + 3, pLink^.nPar);
        IF (nTime = pLink^.nTime) AND (nPar = pLink^.nPar) THEN
            nStep := 9;
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_BAREXP);
        END_IF
    10:
        IF xFaster THEN
            GVL_Doom.fbSounds.S_StartSound(0, GVL_DoomC.SFX_SGCOCK);
        END_IF
        IF xFaster AND (pLink^.nMode = 2) THEN
            Finish();
        ELSIF xFaster THEN
            nPart := 1;
            xFaster := FALSE;
            nWait := 140;
            StartMoving();
        END_IF
ELSE
    nWait := nWait - 1;
    IF nWait = 0 THEN
        nStep := nStep + 1;
        nWait := 35;
    END_IF
END_CASE
''', None),
("method", "LevelName", '''// ---- the name of a level
METHOD PRIVATE LevelName : DINT
VAR_INPUT
    nLevel : DINT;
END_VAR
''', '''IF pLink^.nMode = 2 THEN
    LevelName := pDraw^.Numbered('CWILV00', nLevel);
ELSE
    LevelName := pDraw^.Numbered('WILV00', pLink^.nScoreEpisode * 10 + nLevel);
END_IF
''', "DINT"),
("method", "Middle", '''// ---- draw in the middle, gives the row below it
METHOD PRIVATE Middle : DINT
VAR_INPUT
    nPatch : DINT;
    nY : DINT;
END_VAR
''', '''pDraw^.Patch(nPatch, (320 - pDraw^.Size(nPatch, 0)) / 2, nY);
Middle := nY + 5 * pDraw^.Size(nPatch, 1) / 4;
''', "DINT"),
("method", "DrawNumber", '''// ---- a number of at least nDigits, nX is the right side. Gives the left side
METHOD PRIVATE DrawNumber : DINT
VAR_INPUT
    nX : DINT;
    nY : DINT;
    nNumber : DINT;
    nDigits : DINT;
END_VAR
''', '''WHILE (nDigits > 0) OR (nNumber > 0) DO
    nX := nX - pDraw^.Size(pDraw^.Lump('WINUM0'), 0);
    pDraw^.Patch(pDraw^.Numbered('WINUM0', nNumber MOD 10), nX, nY);
    nNumber := nNumber / 10;
    nDigits := nDigits - 1;
END_WHILE
DrawNumber := nX;
''', "DINT"),
("method", "DrawPercent", '''METHOD PRIVATE DrawPercent
VAR_INPUT
    nY : DINT;
    nNumber : DINT;
END_VAR
VAR
    nX : DINT;
END_VAR
''', '''IF nNumber >= 0 THEN
    pDraw^.Patch(pDraw^.Lump('WIPCNT'), 270, nY);
    nX := DrawNumber(270, nY, nNumber, 1);
END_IF
''', None),
("method", "DrawTime", '''METHOD PRIVATE DrawTime
VAR_INPUT
    nX : DINT;
    nSeconds : DINT;
END_VAR
VAR
    nColon : DINT;
END_VAR
''', '''IF nSeconds < 0 THEN
    RETURN;
END_IF
IF nSeconds > 3599 THEN
    nColon := pDraw^.Lump('WISUCKS');
    pDraw^.Patch(nColon, nX - pDraw^.Size(nColon, 0), 168);
    RETURN;
END_IF
nColon := pDraw^.Lump('WICOLON');
nX := DrawNumber(nX, 168, nSeconds MOD 60, 2) - pDraw^.Size(nColon, 0);
pDraw^.Patch(nColon, nX, 168);
IF nSeconds >= 60 THEN
    nX := DrawNumber(nX, 168, nSeconds / 60, 2);
END_IF
''', None),
("method", "Fits", '''// ---- does a picture at the place of a level fit on the screen?
METHOD PRIVATE Fits : BOOL
VAR_INPUT
    nPatch : DINT;
    nLevel : DINT;
END_VAR
VAR
    nX : DINT;
    nY : DINT;
END_VAR
''', '''nX := arnPlaceX[pLink^.nScoreEpisode * 9 + nLevel] - pDraw^.Size(nPatch, 2);
nY := arnPlaceY[pLink^.nScoreEpisode * 9 + nLevel] - pDraw^.Size(nPatch, 3);
Fits := (nPatch >= 0) AND (nX >= 0) AND (nY >= 0) AND (nX + pDraw^.Size(nPatch, 0) < 320) AND (nY + pDraw^.Size(nPatch, 1) < 200);
''', "BOOL"),
("method", "Mark", '''METHOD PRIVATE Mark
VAR_INPUT
    nPatch : DINT;
    nLevel : DINT;
END_VAR
''', '''IF Fits(nPatch, nLevel) THEN
    pDraw^.Patch(nPatch, arnPlaceX[pLink^.nScoreEpisode * 9 + nLevel], arnPlaceY[pLink^.nScoreEpisode * 9 + nLevel]);
END_IF
''', None),
("method", "Draw", '''// ---- draw everything
METHOD Draw
VAR
    i : DINT;
    n : DINT;
    nLine : DINT;
    nSplat : DINT;
END_VAR
''', '''IF (pLink^.nMode = 2) OR (pLink^.nScoreEpisode >= 3) THEN
    pDraw^.Patch(pDraw^.Lump('INTERPIC'), 0, 0);
ELSE
    pDraw^.Patch(pDraw^.Numbered('WIMAP0', pLink^.nScoreEpisode), 0, 0);
END_IF
IF HasMap() THEN
    FOR i := arnFirst[pLink^.nScoreEpisode] TO arnFirst[pLink^.nScoreEpisode + 1] - 1 DO
        IF arnPicture[i] >= 0 THEN
            n := i - arnFirst[pLink^.nScoreEpisode];
            IF i = 18 THEN
                n := 4; // the same picture
            END_IF
            pDraw^.Patch(pDraw^.Numbered('WIA00000', pLink^.nScoreEpisode * 10000 + n * 100 + arnPicture[i]), arnMoveX[i], arnMoveY[i]);
        END_IF
    END_FOR
END_IF

IF nPart = 0 THEN
    IF pLink^.nLast < 32 THEN
        n := Middle(LevelName(pLink^.nLast), 2);
        n := Middle(pDraw^.Lump('WIF'), n);
    END_IF
    nLine := 3 * pDraw^.Size(pDraw^.Lump('WINUM0'), 1) / 2;
    pDraw^.Patch(pDraw^.Lump('WIOSTK'), 50, 50);
    DrawPercent(50, nKills);
    pDraw^.Patch(pDraw^.Lump('WIOSTI'), 50, 50 + nLine);
    DrawPercent(50 + nLine, nItems);
    pDraw^.Patch(pDraw^.Lump('WISCRT2'), 50, 50 + 2 * nLine);
    DrawPercent(50 + 2 * nLine, nSecrets);
    pDraw^.Patch(pDraw^.Lump('WITIME'), 16, 168);
    DrawTime(144, nTime);
    IF pLink^.nScoreEpisode < 3 THEN
        pDraw^.Patch(pDraw^.Lump('WIPAR'), 176, 168);
        DrawTime(304, nPar);
    END_IF
    RETURN;
END_IF

IF HasMap() THEN
    nSplat := pDraw^.Lump('WISPLAT');
    n := pLink^.nLast;
    IF n = 8 THEN
        n := pLink^.nNext - 1; // from the secret level
    END_IF
    FOR i := 0 TO n DO
        Mark(nSplat, i);
    END_FOR
    IF pLink^.nSecretLevel <> 0 THEN
        Mark(nSplat, 8);
    END_IF
    IF xPointer OR (nPart = 2) THEN
        n := pDraw^.Lump('WIURH0');
        IF NOT Fits(n, pLink^.nNext) THEN
            n := pDraw^.Lump('WIURH1');
        END_IF
        Mark(n, pLink^.nNext);
    END_IF
END_IF
IF (pLink^.nMode <> 2) OR (pLink^.nNext <> 30) THEN
    n := LevelName(pLink^.nNext);
    i := pDraw^.Lump('WIENTER');
    pDraw^.Patch(i, (320 - pDraw^.Size(i, 0)) / 2, 2);
    i := Middle(n, 2 + 5 * pDraw^.Size(n, 1) / 4);
END_IF
''', None),
("fb", "FB_DoomScreen", '''// Everything on the screen: which parts are shown, in which order, and the
// melt from one picture to the next. Also decides who gets a key.
// Translated from id Software's d_main.c, r_draw.c and f_wipe.c (GPL version 2).
FUNCTION_BLOCK FB_DoomScreen
VAR_OUTPUT
    xReady : BOOL;
    xMelting : BOOL; // call Melt for every clock step until this is FALSE
END_VAR
VAR
    fbDraw : FB_DoomDraw;
    fbRender : FB_DoomRender;
    fbBar : FB_DoomBar;
    fbHud : FB_DoomHud;
    fbMenu : FB_DoomMenu;
    fbMap : FB_DoomMap;
    fbScore : FB_DoomScore;
    fbEnding : FB_DoomEnding;
    pLink : POINTER TO ST_DoomLink;
    nPalettes : DINT; // position of PLAYPAL
    // ---- the last picture
    nOldState : DINT := -1;
    xMenuWas : BOOL;
    xViewWas : BOOL;
    nBorder : DINT; // pictures in which the border hides the message
    nStarts : DINT;
    nBarPalette : DINT := -1;
    nPalette : DINT;
    nGamma : DINT;
    // ---- the frame around a small view
    nFrameBlocks : DINT;
    arFrame : ARRAY[0..63999] OF BYTE;
    // ---- melt
    arFrom : ARRAY[0..63999] OF BYTE;
    arTo : ARRAY[0..63999] OF BYTE;
    arnMelt : ARRAY[0..159] OF DINT; // finished rows, below 0 = not started
END_VAR
''', '''
''', None),
("method", "Prepare", '''// ---- before the first picture, a part per cycle. xReady when done
METHOD Prepare
VAR_INPUT
    pShared : POINTER TO ST_DoomLink;
END_VAR
''', '''pLink := pShared;
IF NOT fbRender.xReady THEN
    fbRender.Prepare(pLink); // a few textures per cycle
END_IF
IF (pLink^.nState = 1) OR NOT fbRender.xReady THEN
    RETURN; // the game does not wait yet
END_IF
fbDraw.pScreen := pLink^.pScreen;
fbDraw.Prepare(pLink);
fbBar.Prepare(pLink, ADR(fbDraw));
fbHud.Prepare(pLink, ADR(fbDraw));
fbMenu.Prepare(pLink, ADR(fbDraw));
fbMap.Prepare(pLink, ADR(fbDraw));
fbScore.Prepare(pLink, ADR(fbDraw));
fbEnding.Prepare(pLink, ADR(fbDraw), ADR(fbRender));
nPalettes := fbDraw.Lump('PLAYPAL');
nGamma := pLink^.nGamma;
xReady := TRUE;
''', None),
("method", "Key", '''// ---- who gets this key? 0 = used here, 1 = the game, 2 = used here, but it may be part of a cheat
METHOD Key : DINT
VAR_INPUT
    nKey : DINT;
    xDown : BOOL;
    nTyped : DINT;
END_VAR
''', '''Key := 0;
IF NOT xDown THEN
    IF pLink^.nDemo = 0 THEN
        Key := 1;
        fbMap.KeyUp(nKey);
    END_IF
    RETURN;
END_IF
IF fbMenu.Key(nKey, nTyped) THEN
    IF fbMenu.WasMessages() THEN
        fbHud.Force();
    END_IF
    RETURN;
END_IF
IF pLink^.nDemo <> 0 THEN
    fbMenu.Open(); // any key
    RETURN;
END_IF
Key := 1;
IF pLink^.nGameState = 0 THEN
    IF fbHud.Key(nKey) THEN
        Key := 0;
    ELSIF fbMap.Key(nKey, nTyped) THEN
        Key := 2;
    END_IF
END_IF
''', "DINT"),
("method", "Count", '''// ---- after every step of the game, in DOOM's order
METHOD Count
''', '''IF pLink^.nGameState = 0 THEN
    fbBar.Tick();
    fbMap.Tick();
    fbHud.Tick();
ELSIF pLink^.nGameState = 1 THEN
    fbScore.Tick();
END_IF
''', None),
("method", "Resize", '''// ---- work that takes long: a new screen size. TRUE = did something, draw in the next cycle
METHOD Resize : BOOL
''', '''Resize := fbRender.SetSize(pLink);
''', "BOOL"),
("method", "Draw", '''// ---- draw one complete picture
METHOD Draw
VAR
    xLevel : BOOL;
    xMap : BOOL;
    xFrame : BOOL;
    nTop : DINT;
END_VAR
''', '''IF pLink^.nWipe <> 0 THEN
    CopyScreen(ADR(arFrom), ADR(pLink^.pScreen^));
END_IF
xLevel := (pLink^.nGameState = 0) AND (pLink^.nGameTic > 0);
xMap := pLink^.nMapActive <> 0;
IF fbMenu.WasSized() THEN
    nOldState := -1;
    nBorder := 3;
END_IF
nTop := 0;
IF pLink^.nBlocks < 10 THEN
    nTop := (168 - pLink^.nBlocks * 168 / 10 / 8 * 8) / 2;
END_IF

IF xLevel THEN
    IF xMap THEN
        fbMap.Draw();
    ELSE
        fbRender.DrawView(pLink);
    END_IF
    IF xMap OR (pLink^.nBlocks < 11) THEN
        fbBar.Draw();
    END_IF
    // The frame covers the message for a moment when something changed
    xFrame := NOT xMap AND (pLink^.nBlocks < 10);
    IF nOldState <> 0 THEN
        xViewWas := FALSE;
    END_IF
    IF xFrame AND ((pLink^.nMenuActive <> 0) OR xMenuWas OR NOT xViewWas) THEN
        nBorder := 3;
    END_IF
    IF xFrame AND (nBorder > 0) THEN
        nBorder := nBorder - 1;
        fbHud.Draw();
        DrawFrame(nTop);
    ELSE
        IF xFrame THEN
            DrawFrame(nTop);
        END_IF
        fbHud.Draw();
    END_IF
ELSIF pLink^.nGameState = 1 THEN
    fbScore.Draw();
ELSIF pLink^.nGameState = 2 THEN
    fbEnding.Draw();
ELSIF pLink^.nGameState = 3 THEN
    fbDraw.Patch(fbDraw.Position(fbDraw.Number(ADR(pLink^.arPage))), 0, 0);
END_IF
ChoosePalette(xLevel);
xMenuWas := pLink^.nMenuActive <> 0;
xViewWas := pLink^.nViewActive <> 0;
nOldState := pLink^.nGameState;

IF pLink^.nPaused <> 0 THEN
    IF xMap THEN
        nTop := 0;
    END_IF
    fbDraw.Patch(fbDraw.Lump('M_PAUSE'), 126, nTop + 4);
END_IF
fbMenu.Draw();
IF pLink^.nWipe <> 0 THEN
    CopyScreen(ADR(arTo), ADR(pLink^.pScreen^));
    StartMelt();
END_IF
''', None),
("method", "ChoosePalette", '''// ---- the colors of this picture
METHOD PRIVATE ChoosePalette
VAR_INPUT
    xLevel : BOOL;
END_VAR
VAR
    n : DINT;
    pFrom : POINTER TO BYTE;
    pBright : POINTER TO BYTE;
END_VAR
''', '''IF nStarts <> pLink^.nStarts THEN
    nStarts := pLink^.nStarts;
    nBarPalette := -1;
END_IF
IF nGamma <> pLink^.nGamma THEN
    nGamma := pLink^.nGamma;
    nPalette := 0;
END_IF
IF xLevel THEN
    n := fbBar.Palette();
    IF n <> nBarPalette THEN
        nBarPalette := n;
        nPalette := n;
    END_IF
ELSIF pLink^.nGameState <> nOldState THEN
    nPalette := 0;
END_IF
pFrom := ADR(pLink^.pWad[nPalettes + nPalette * 768]);
pBright := ADR(pLink^.pGamma[nGamma * 256]);
FOR n := 0 TO 767 DO
    pLink^.arPicture[n] := pBright[BYTE_TO_DINT(pFrom[n])];
END_FOR
''', None),
("method", "DrawFrame", '''// ---- the frame around a small view
METHOD PRIVATE DrawFrame
VAR_INPUT
    nTop : DINT;
END_VAR
VAR
    y : DINT;
    i : DINT;
    nSide : DINT;
    pFrom : POINTER TO LWORD;
    pTo : POINTER TO LWORD;
END_VAR
''', '''nSide := (320 - pLink^.nBlocks * 32) / 2;
IF nFrameBlocks <> pLink^.nBlocks THEN
    BuildFrame(nSide, nTop);
END_IF
pFrom := ADR(arFrame);
pTo := ADR(pLink^.pScreen^);
FOR y := 0 TO 167 DO
    IF (y < nTop) OR (y >= 168 - nTop) THEN
        FOR i := 0 TO 39 DO
            pTo[i] := pFrom[i];
        END_FOR
    ELSE
        FOR i := 0 TO nSide / 8 - 1 DO
            pTo[i] := pFrom[i];
            pTo[39 - i] := pFrom[39 - i];
        END_FOR
    END_IF
    pTo := pTo + 320;
    pFrom := pFrom + 320;
END_FOR
''', None),
("method", "BuildFrame", '''METHOD PRIVATE BuildFrame
VAR_INPUT
    nSide : DINT;
    nTop : DINT;
END_VAR
VAR
    n : DINT;
    nWidth : DINT;
    nHeight : DINT;
END_VAR
''', '''nFrameBlocks := pLink^.nBlocks;
nWidth := 320 - 2 * nSide;
nHeight := 168 - 2 * nTop;
fbDraw.pScreen := ADR(arFrame);
IF pLink^.nMode = 2 THEN
    fbDraw.Tiles(fbDraw.Lump('GRNROCK'), 168);
ELSE
    fbDraw.Tiles(fbDraw.Lump('FLOOR7_2'), 168);
END_IF
FOR n := 0 TO nWidth / 8 - 1 DO
    fbDraw.Patch(fbDraw.Lump('BRDR_T'), nSide + n * 8, nTop - 8);
    fbDraw.Patch(fbDraw.Lump('BRDR_B'), nSide + n * 8, nTop + nHeight);
END_FOR
FOR n := 0 TO (nHeight + 7) / 8 - 1 DO
    fbDraw.Patch(fbDraw.Lump('BRDR_L'), nSide - 8, nTop + n * 8);
    fbDraw.Patch(fbDraw.Lump('BRDR_R'), nSide + nWidth, nTop + n * 8);
END_FOR
fbDraw.Patch(fbDraw.Lump('BRDR_TL'), nSide - 8, nTop - 8);
fbDraw.Patch(fbDraw.Lump('BRDR_TR'), nSide + nWidth, nTop - 8);
fbDraw.Patch(fbDraw.Lump('BRDR_BL'), nSide - 8, nTop + nHeight);
fbDraw.Patch(fbDraw.Lump('BRDR_BR'), nSide + nWidth, nTop + nHeight);
fbDraw.pScreen := pLink^.pScreen;
''', None),
("method", "CopyScreen", '''METHOD PRIVATE CopyScreen
VAR_INPUT
    pTo : POINTER TO LWORD;
    pFrom : POINTER TO LWORD;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := 0 TO 7999 DO
    pTo[i] := pFrom[i];
END_FOR
''', None),
("method", "StartMelt", '''// ---- the old picture melts in 160 columns, each one starts a little later
METHOD PRIVATE StartMelt
VAR
    i : DINT;
    n : DINT;
END_VAR
''', '''n := -(DoomRandom(pLink) MOD 16);
arnMelt[0] := n;
FOR i := 1 TO 319 DO
    n := n + DoomRandom(pLink) MOD 3 - 1;
    n := LIMIT(-15, n, 0);
    IF i < 160 THEN
        arnMelt[i] := n;
    END_IF
END_FOR
xMelting := TRUE;
''', None),
("method", "Show", '''// ---- give the finished picture to the browser
METHOD Show
VAR
    udiNext : UDINT;
    nSlot : DINT;
END_VAR
''', '''udiNext := GVL_DoomGame.udiNewest + 1;
nSlot := UDINT_TO_DINT(udiNext MOD 4);
GVL_DoomGame.arPictures[nSlot].arData := pLink^.arPicture;
GVL_DoomGame.arPictures[nSlot].arVoices := GVL_Doom.fbSounds.arVoices;
GVL_DoomGame.arPictures[nSlot].Magic := 16#4D4F4F44;
GVL_DoomGame.arPictures[nSlot].PictureNo := udiNext;
GVL_DoomGame.udiNewest := udiNext;
''', None),
("method", "Melt", '''// ---- one step of the melt
METHOD Melt
VAR
    i : DINT;
    y : DINT;
    pOld : POINTER TO WORD;
    pNew : POINTER TO WORD;
    pTo : POINTER TO WORD;
END_VAR
''', '''xMelting := FALSE;
FOR i := 0 TO 159 DO
    IF arnMelt[i] < 0 THEN
        arnMelt[i] := arnMelt[i] + 1;
        xMelting := TRUE;
    ELSIF arnMelt[i] < 200 THEN
        IF arnMelt[i] < 16 THEN
            arnMelt[i] := arnMelt[i] * 2 + 1;
        ELSE
            arnMelt[i] := MIN(arnMelt[i] + 8, 200);
        END_IF
        xMelting := TRUE;
    END_IF
    pNew := ADR(arTo[i * 2]);
    pOld := ADR(arFrom[i * 2]);
    pTo := ADR(pLink^.pScreen[i * 2]);
    FOR y := 0 TO 199 DO
        IF y < arnMelt[i] THEN
            pTo[0] := pNew[0];
            pNew := pNew + 320;
        ELSE
            pTo[0] := pOld[0];
            pOld := pOld + 320;
        END_IF
        pTo := pTo + 320;
    END_FOR
END_FOR
fbMenu.Draw();
''', None),
("fb", "FB_DoomSight", '''// Can one thing see another?.
// Translated from id Software's p_sight.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomSight
''', '''
''', None),
("method", "P_DivlineSide", '''// Returns side 0 (front), 1 (back), or 2 (on).
METHOD P_DivlineSide : DINT
VAR_INPUT
    x : DINT;
    y : DINT;
    node : POINTER TO divline_t;
END_VAR
VAR
    dx : DINT;
    dy : DINT;
    left1 : DINT;
    right1 : DINT;
END_VAR
''', '''IF node^.dx = 0 THEN
    IF x = node^.x THEN
        P_DivlineSide := 2;
        RETURN;
    END_IF
    IF x <= node^.x THEN
        P_DivlineSide := BOOL_TO_DINT(node^.dy > 0);
        RETURN;
    END_IF
    P_DivlineSide := BOOL_TO_DINT(node^.dy < 0);
    RETURN;
END_IF
IF node^.dy = 0 THEN
    IF x = node^.y THEN
        P_DivlineSide := 2;
        RETURN;
    END_IF
    IF y <= node^.y THEN
        P_DivlineSide := BOOL_TO_DINT(node^.dx < 0);
        RETURN;
    END_IF
    P_DivlineSide := BOOL_TO_DINT(node^.dx > 0);
    RETURN;
END_IF
dx := x - node^.x;
dy := y - node^.y;
left1 := DoomShr(node^.dy, GVL_DoomC.FRACBITS) * DoomShr(dx, GVL_DoomC.FRACBITS);
right1 := DoomShr(dy, GVL_DoomC.FRACBITS) * DoomShr(node^.dx, GVL_DoomC.FRACBITS);
IF right1 < left1 THEN
    // front side
    P_DivlineSide := 0;
    RETURN;
END_IF
IF left1 = right1 THEN
    P_DivlineSide := 2;
    RETURN;
END_IF
// back side
P_DivlineSide := 1;
''', "DINT"),
("method", "P_InterceptVector2", '''// Returns the fractional intercept point
// along the first divline.
// This is only called by the addthings and addlines traversers.
METHOD P_InterceptVector2 : DINT
VAR_INPUT
    v2 : POINTER TO divline_t;
    v1 : POINTER TO divline_t;
END_VAR
VAR
    frac : DINT;
    num : DINT;
    den : DINT;
END_VAR
''', '''den := DoomMul(DoomShr(v1^.dy, 8), v2^.dx) - DoomMul(DoomShr(v1^.dx, 8), v2^.dy);
IF den = 0 THEN
    P_InterceptVector2 := 0;
    RETURN;
END_IF
num := DoomMul(DoomShr(v1^.x - v2^.x, 8), v1^.dy) + DoomMul(DoomShr(v2^.y - v1^.y, 8), v1^.dx);
frac := DoomDiv(num, den);
P_InterceptVector2 := frac;
''', "DINT"),
("method", "P_CrossSubsector", '''// Returns true
// if strace crosses the given subsector successfully.
METHOD P_CrossSubsector : BOOL
VAR_INPUT
    num : DINT;
END_VAR
VAR
    seg : POINTER TO seg_t;
    line : POINTER TO line_t;
    s1 : DINT;
    s2 : DINT;
    count : DINT;
    sub1 : POINTER TO subsector_t;
    front : POINTER TO sector_t;
    back : POINTER TO sector_t;
    opentop : DINT;
    openbottom : DINT;
    divl : divline_t;
    v1 : POINTER TO vertex_t;
    v2 : POINTER TO vertex_t;
    frac : DINT;
    slope : DINT;
END_VAR
''', '''IF num >= GVL_Doom.numsubsectors THEN
    GVL_Doom.sError := 'P_CrossSubsector: ss';
    RETURN;
END_IF
sub1 := ADR(GVL_Doom.subsectors[num]);
// check lines
count := INT_TO_DINT(sub1^.numlines);
seg := ADR(GVL_Doom.segs[INT_TO_DINT(sub1^.firstline)]);
WHILE count <> 0 DO
    line := seg^.linedef;
    // allready checked other side?
    IF line^.validcount = GVL_Doom.validcount THEN
        seg := ADR(seg[1]);
        count := count - 1;
        CONTINUE;
    END_IF
    line^.validcount := GVL_Doom.validcount;
    v1 := line^.v1;
    v2 := line^.v2;
    s1 := P_DivlineSide(v1^.x, v1^.y, ADR(GVL_Doom.strace));
    s2 := P_DivlineSide(v2^.x, v2^.y, ADR(GVL_Doom.strace));
    // line isn't crossed?
    IF s1 = s2 THEN
        seg := ADR(seg[1]);
        count := count - 1;
        CONTINUE;
    END_IF
    divl.x := v1^.x;
    divl.y := v1^.y;
    divl.dx := v2^.x - v1^.x;
    divl.dy := v2^.y - v1^.y;
    s1 := P_DivlineSide(GVL_Doom.strace.x, GVL_Doom.strace.y, ADR(divl));
    s2 := P_DivlineSide(GVL_Doom.t2x, GVL_Doom.t2y, ADR(divl));
    // line isn't crossed?
    IF s1 = s2 THEN
        seg := ADR(seg[1]);
        count := count - 1;
        CONTINUE;
    END_IF
    IF line^.backsector = 0 THEN
        P_CrossSubsector := FALSE;
        RETURN;
    END_IF
    // stop because it is not two sided anyway
    // might do this after updating validcount?
    IF (line^.flags AND GVL_DoomC.ML_TWOSIDED) = 0 THEN
        P_CrossSubsector := FALSE;
        RETURN;
    END_IF
    // crosses a two sided line
    front := seg^.frontsector;
    back := seg^.backsector;
    // no wall to block sight with?
    IF front^.floorheight = back^.floorheight AND_THEN front^.ceilingheight = back^.ceilingheight THEN
        seg := ADR(seg[1]);
        count := count - 1;
        CONTINUE;
    END_IF
    // possible occluder
    // because of ceiling height differences
    IF front^.ceilingheight < back^.ceilingheight THEN
        opentop := front^.ceilingheight;
    ELSE
        opentop := back^.ceilingheight;
    END_IF
    // because of ceiling height differences
    IF front^.floorheight > back^.floorheight THEN
        openbottom := front^.floorheight;
    ELSE
        openbottom := back^.floorheight;
    END_IF
    // quick test for totally closed doors
    IF openbottom >= opentop THEN
        // stop
        P_CrossSubsector := FALSE;
        RETURN;
    END_IF
    frac := P_InterceptVector2(ADR(GVL_Doom.strace), ADR(divl));
    IF front^.floorheight <> back^.floorheight THEN
        slope := DoomDiv(openbottom - GVL_Doom.sightzstart, frac);
        IF slope > GVL_Doom.bottomslope THEN
            GVL_Doom.bottomslope := slope;
        END_IF
    END_IF
    IF front^.ceilingheight <> back^.ceilingheight THEN
        slope := DoomDiv(opentop - GVL_Doom.sightzstart, frac);
        IF slope < GVL_Doom.topslope THEN
            GVL_Doom.topslope := slope;
        END_IF
    END_IF
    IF GVL_Doom.topslope <= GVL_Doom.bottomslope THEN
        // stop
        P_CrossSubsector := FALSE;
        RETURN;
    END_IF
    seg := ADR(seg[1]);
    count := count - 1;
END_WHILE
// passed the subsector ok
P_CrossSubsector := TRUE;
''', "BOOL"),
("method", "P_CrossBSPNode", '''// Returns true
// if strace crosses the given node successfully.
{attribute 'estimated-stack-usage' := '8000'}
METHOD P_CrossBSPNode : BOOL
VAR_INPUT
    bspnum : DINT;
END_VAR
VAR
    bsp : POINTER TO node_t;
    side : DINT;
END_VAR
''', '''IF DWORD_TO_DINT(DINT_TO_DWORD(bspnum) AND 16#8000) <> 0 THEN
    IF bspnum = -1 THEN
        P_CrossBSPNode := P_CrossSubsector(0);
        RETURN;
    ELSE
        P_CrossBSPNode := P_CrossSubsector(DWORD_TO_DINT(DINT_TO_DWORD(bspnum) AND NOT 16#8000));
        RETURN;
    END_IF
END_IF
bsp := ADR(GVL_Doom.nodes[bspnum]);
// decide which side the start point is on
side := P_DivlineSide(GVL_Doom.strace.x, GVL_Doom.strace.y, ADR(bsp^));
IF side = 2 THEN
    side := 0;
END_IF
// cross the starting side
IF NOT THIS^.P_CrossBSPNode(WORD_TO_DINT(bsp^.arChildren[side])) THEN
    P_CrossBSPNode := FALSE;
    RETURN;
END_IF
// the partition plane is crossed here
IF side = P_DivlineSide(GVL_Doom.t2x, GVL_Doom.t2y, ADR(bsp^)) THEN
    // the line doesn't touch the other side
    P_CrossBSPNode := TRUE;
    RETURN;
END_IF
// cross the ending side
P_CrossBSPNode := THIS^.P_CrossBSPNode(WORD_TO_DINT(bsp^.arChildren[DWORD_TO_DINT(DINT_TO_DWORD(side) XOR 1)]));
''', "BOOL"),
("method", "P_CheckSight", '''// Returns true
// if a straight line between t1 and t2 is unobstructed.
// Uses REJECT.
METHOD P_CheckSight : BOOL
VAR_INPUT
    t1 : POINTER TO mobj_t;
    t2 : POINTER TO mobj_t;
END_VAR
VAR
    s1 : DINT;
    s2 : DINT;
    pnum : DINT;
    bytenum : DINT;
    bitnum : DINT;
END_VAR
''', '''// First check for trivial rejection.
// Determine subsector entries in REJECT table.
s1 := t1^.subsector^.sector^.nIndex;
s2 := t2^.subsector^.sector^.nIndex;
pnum := s1 * GVL_Doom.numsectors + s2;
bytenum := DoomShr(pnum, 3);
bitnum := DWORD_TO_DINT(SHL(DWORD#1, DWORD_TO_DINT(DINT_TO_DWORD(pnum) AND 7)));
// Check in REJECT table.
IF DWORD_TO_DINT(DINT_TO_DWORD(BYTE_TO_DINT(GVL_Doom.rejectmatrix[bytenum])) AND DINT_TO_DWORD(bitnum)) <> 0 THEN
    GVL_Doom.arSightcounts[0] := GVL_Doom.arSightcounts[0] + 1;
    // can't possibly be connected
    P_CheckSight := FALSE;
    RETURN;
END_IF
// An unobstructed LOS is possible.
// Now look from eyes of t1 to any part of t2.
GVL_Doom.arSightcounts[1] := GVL_Doom.arSightcounts[1] + 1;
GVL_Doom.validcount := GVL_Doom.validcount + 1;
GVL_Doom.sightzstart := t1^.z + t1^.height - DoomShr(t1^.height, 2);
GVL_Doom.topslope := t2^.z + t2^.height - GVL_Doom.sightzstart;
GVL_Doom.bottomslope := t2^.z - GVL_Doom.sightzstart;
GVL_Doom.strace.x := t1^.x;
GVL_Doom.strace.y := t1^.y;
GVL_Doom.t2x := t2^.x;
GVL_Doom.t2y := t2^.y;
GVL_Doom.strace.dx := t2^.x - t1^.x;
GVL_Doom.strace.dy := t2^.y - t1^.y;
// the head node is the last node output
P_CheckSight := THIS^.P_CrossBSPNode(GVL_Doom.numnodes - 1);
''', "BOOL"),
("fb", "FB_DoomSpecials", '''// Special lines and rooms, moving wall pictures.
// Translated from id Software's p_spec.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomSpecials
''', '''
''', None),
("method", "P_InitPicAnims", '''METHOD P_InitPicAnims
VAR
    i : DINT;
END_VAR
''', '''// Init animation. The first 9 are floors, the others are walls
GVL_Doom.numanims := 0;
FOR i := 0 TO 21 DO
    IF i >= 9 THEN
        // different episode ?
        IF GVL_Doom.fbFiles.R_CheckTextureNumForName(GVL_Doom.arAnimstart[i]) = -1 THEN
            CONTINUE;
        END_IF
        GVL_Doom.arAnims[GVL_Doom.numanims].picnum := GVL_Doom.fbFiles.R_TextureNumForName(GVL_Doom.arAnimend[i]);
        GVL_Doom.arAnims[GVL_Doom.numanims].basepic := GVL_Doom.fbFiles.R_TextureNumForName(GVL_Doom.arAnimstart[i]);
    ELSE
        IF GVL_Doom.fbFiles.W_CheckNumForName(GVL_Doom.arAnimstart[i]) = -1 THEN
            CONTINUE;
        END_IF
        GVL_Doom.arAnims[GVL_Doom.numanims].picnum := GVL_Doom.fbFiles.R_FlatNumForName(GVL_Doom.arAnimend[i]);
        GVL_Doom.arAnims[GVL_Doom.numanims].basepic := GVL_Doom.fbFiles.R_FlatNumForName(GVL_Doom.arAnimstart[i]);
    END_IF
    GVL_Doom.arAnims[GVL_Doom.numanims].xIstexture := i >= 9;
    GVL_Doom.arAnims[GVL_Doom.numanims].numpics := GVL_Doom.arAnims[GVL_Doom.numanims].picnum - GVL_Doom.arAnims[GVL_Doom.numanims].basepic + 1;
    IF GVL_Doom.arAnims[GVL_Doom.numanims].numpics < 2 THEN
        GVL_Doom.sError := 'P_InitPicAnims: bad cycle';
        RETURN;
    END_IF
    GVL_Doom.arAnims[GVL_Doom.numanims].speed := 8;
    GVL_Doom.numanims := GVL_Doom.numanims + 1;
END_FOR
''', None),
("method", "getSide", '''// UTILITIES
// getSide()
// Will return a side_t*
// given the number of the current sector,
// the line number, and the side (0/1) that you want.
METHOD getSide : POINTER TO side_t
VAR_INPUT
    currentSector : DINT;
    line : DINT;
    side : DINT;
END_VAR
''', '''getSide := ADR(GVL_Doom.sides[INT_TO_DINT(GVL_Doom.sectors[currentSector].lines[line]^.arSidenum[side])]);
''', "POINTER"),
("method", "getSector", '''// getSector()
// Will return a sector_t*
// given the number of the current sector,
// the line number and the side (0/1) that you want.
METHOD getSector : POINTER TO sector_t
VAR_INPUT
    currentSector : DINT;
    line : DINT;
    side : DINT;
END_VAR
''', '''getSector := GVL_Doom.sides[INT_TO_DINT(GVL_Doom.sectors[currentSector].lines[line]^.arSidenum[side])].sector;
''', "POINTER"),
("method", "twoSided", '''// twoSided()
// Given the sector number and the line number,
// it will tell you whether the line is two-sided or not.
METHOD twoSided : DINT
VAR_INPUT
    sector : DINT;
    line : DINT;
END_VAR
''', '''twoSided := DWORD_TO_DINT(GVL_Doom.sectors[sector].lines[line]^.flags AND GVL_DoomC.ML_TWOSIDED);
''', "DINT"),
("method", "getNextSector", '''// getNextSector()
// Return sector_t * of sector next to current.
// NULL if not two-sided line
METHOD getNextSector : POINTER TO sector_t
VAR_INPUT
    line : POINTER TO line_t;
    sec : POINTER TO sector_t;
END_VAR
''', '''IF (line^.flags AND GVL_DoomC.ML_TWOSIDED) = 0 THEN
    getNextSector := 0;
    RETURN;
END_IF
IF line^.frontsector = sec THEN
    getNextSector := line^.backsector;
    RETURN;
END_IF
getNextSector := line^.frontsector;
''', "POINTER"),
("method", "P_FindLowestFloorSurrounding", '''// P_FindLowestFloorSurrounding()
// FIND LOWEST FLOOR HEIGHT IN SURROUNDING SECTORS
METHOD P_FindLowestFloorSurrounding : DINT
VAR_INPUT
    sec : POINTER TO sector_t;
END_VAR
VAR
    i : DINT;
    check : POINTER TO line_t;
    other : POINTER TO sector_t;
    floor : DINT;
END_VAR
''', '''floor := sec^.floorheight;
i := 0;
WHILE i < sec^.linecount DO
    check := sec^.lines[i];
    other := getNextSector(check, sec);
    IF other = 0 THEN
        i := i + 1;
        CONTINUE;
    END_IF
    IF other^.floorheight < floor THEN
        floor := other^.floorheight;
    END_IF
    i := i + 1;
END_WHILE
P_FindLowestFloorSurrounding := floor;
''', "DINT"),
("method", "P_FindHighestFloorSurrounding", '''// P_FindHighestFloorSurrounding()
// FIND HIGHEST FLOOR HEIGHT IN SURROUNDING SECTORS
METHOD P_FindHighestFloorSurrounding : DINT
VAR_INPUT
    sec : POINTER TO sector_t;
END_VAR
VAR
    i : DINT;
    check : POINTER TO line_t;
    other : POINTER TO sector_t;
    floor : DINT;
END_VAR
''', '''floor := -500 * GVL_DoomC.FRACUNIT;
i := 0;
WHILE i < sec^.linecount DO
    check := sec^.lines[i];
    other := getNextSector(check, sec);
    IF other = 0 THEN
        i := i + 1;
        CONTINUE;
    END_IF
    IF other^.floorheight > floor THEN
        floor := other^.floorheight;
    END_IF
    i := i + 1;
END_WHILE
P_FindHighestFloorSurrounding := floor;
''', "DINT"),
("method", "P_FindNextHighestFloor", '''// FIND NEXT HIGHEST FLOOR IN SURROUNDING SECTORS
// Note: this should be doable w/o a fixed array.
// Thanks to entryway for the Vanilla overflow emulation.
// 20 adjoining sectors max!
METHOD P_FindNextHighestFloor : DINT
VAR_INPUT
    sec : POINTER TO sector_t;
    currentheight : DINT;
END_VAR
VAR
    i : DINT;
    h : DINT;
    min1 : DINT;
    check : POINTER TO line_t;
    other : POINTER TO sector_t;
    height : DINT;
    arHeightlist : ARRAY[0..21] OF DINT;
    nT1 : DINT;
END_VAR
''', '''height := currentheight;
i := 0;
h := 0;
WHILE i < sec^.linecount DO
    check := sec^.lines[i];
    other := getNextSector(check, sec);
    IF other = 0 THEN
        i := i + 1;
        CONTINUE;
    END_IF
    IF other^.floorheight > height THEN
        // Emulation of memory (stack) overflow
        IF h = GVL_DoomC.MAX_ADJOINING_SECTORS + 1 THEN
            height := other^.floorheight;
        ELSIF h = GVL_DoomC.MAX_ADJOINING_SECTORS + 2 THEN
            // Fatal overflow: game crashes at 22 textures
            GVL_Doom.sError := 'Sector with more than 22 adjoining sectors';
            RETURN;
        END_IF
        nT1 := h;
        h := h + 1;
        arHeightlist[nT1] := other^.floorheight;
    END_IF
    i := i + 1;
END_WHILE
// Find lowest height in list
IF h = 0 THEN
    P_FindNextHighestFloor := currentheight;
    RETURN;
END_IF
min1 := arHeightlist[0];
// Range checking?
FOR i := 1 TO h - 1 DO
    IF arHeightlist[i] < min1 THEN
        min1 := arHeightlist[i];
    END_IF
END_FOR
P_FindNextHighestFloor := min1;
''', "DINT"),
("method", "P_FindLowestCeilingSurrounding", '''// FIND LOWEST CEILING IN THE SURROUNDING SECTORS
METHOD P_FindLowestCeilingSurrounding : DINT
VAR_INPUT
    sec : POINTER TO sector_t;
END_VAR
VAR
    i : DINT;
    check : POINTER TO line_t;
    other : POINTER TO sector_t;
    height : DINT;
END_VAR
''', '''height := 2147483647;
i := 0;
WHILE i < sec^.linecount DO
    check := sec^.lines[i];
    other := getNextSector(check, sec);
    IF other = 0 THEN
        i := i + 1;
        CONTINUE;
    END_IF
    IF other^.ceilingheight < height THEN
        height := other^.ceilingheight;
    END_IF
    i := i + 1;
END_WHILE
P_FindLowestCeilingSurrounding := height;
''', "DINT"),
("method", "P_FindHighestCeilingSurrounding", '''// FIND HIGHEST CEILING IN THE SURROUNDING SECTORS
METHOD P_FindHighestCeilingSurrounding : DINT
VAR_INPUT
    sec : POINTER TO sector_t;
END_VAR
VAR
    i : DINT;
    check : POINTER TO line_t;
    other : POINTER TO sector_t;
    height : DINT;
END_VAR
''', '''height := 0;
i := 0;
WHILE i < sec^.linecount DO
    check := sec^.lines[i];
    other := getNextSector(check, sec);
    IF other = 0 THEN
        i := i + 1;
        CONTINUE;
    END_IF
    IF other^.ceilingheight > height THEN
        height := other^.ceilingheight;
    END_IF
    i := i + 1;
END_WHILE
P_FindHighestCeilingSurrounding := height;
''', "DINT"),
("method", "P_FindSectorFromLineTag", '''// RETURN NEXT SECTOR # THAT LINE TAG REFERS TO
METHOD P_FindSectorFromLineTag : DINT
VAR_INPUT
    line : POINTER TO line_t;
    start : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''FOR i := start + 1 TO GVL_Doom.numsectors - 1 DO
    IF INT_TO_DINT(GVL_Doom.sectors[i].tag) = INT_TO_DINT(line^.tag) THEN
        P_FindSectorFromLineTag := i;
        RETURN;
    END_IF
END_FOR
P_FindSectorFromLineTag := -1;
''', "DINT"),
("method", "P_FindMinSurroundingLight", '''// Find minimum light from an adjacent sector
METHOD P_FindMinSurroundingLight : DINT
VAR_INPUT
    sector : POINTER TO sector_t;
    max1 : DINT;
END_VAR
VAR
    i : DINT;
    min1 : DINT;
    line : POINTER TO line_t;
    check : POINTER TO sector_t;
END_VAR
''', '''min1 := max1;
i := 0;
WHILE i < sector^.linecount DO
    line := sector^.lines[i];
    check := getNextSector(line, sector);
    IF check = 0 THEN
        i := i + 1;
        CONTINUE;
    END_IF
    IF INT_TO_DINT(check^.lightlevel) < min1 THEN
        min1 := INT_TO_DINT(check^.lightlevel);
    END_IF
    i := i + 1;
END_WHILE
P_FindMinSurroundingLight := min1;
''', "DINT"),
("method", "P_CrossSpecialLine", '''// EVENTS
// Events are operations triggered by using, crossing,
// or shooting special lines, or by timed thinkers.
// P_CrossSpecialLine - TRIGGER
// Called every time a thing origin is about
// to cross a line with a non 0 special.
METHOD P_CrossSpecialLine
VAR_INPUT
    linenum : DINT;
    side : DINT;
    thing : POINTER TO mobj_t;
END_VAR
VAR
    line : POINTER TO line_t;
    ok : DINT;
END_VAR
''', '''line := ADR(GVL_Doom.lines[linenum]);
// Triggers that other things can activate
IF thing^.player = 0 THEN
    // Things that should NOT trigger specials...
    CASE thing^.kind OF
        33, 34, 35, 31, 32, 16: // MT_ROCKET, MT_PLASMA, MT_BFG, MT_TROOPSHOT, MT_HEADSHOT, MT_BRUISERSHOT
            RETURN;
    END_CASE
    ok := 0;
    CASE INT_TO_DINT(line^.special) OF
        39, 97, 125, 126, 4, 10, 88:
            // TELEPORT TRIGGER
            // TELEPORT RETRIGGER
            // TELEPORT MONSTERONLY TRIGGER
            // TELEPORT MONSTERONLY RETRIGGER
            // RAISE DOOR
            // PLAT DOWN-WAIT-UP-STAY TRIGGER
            // PLAT DOWN-WAIT-UP-STAY RETRIGGER
            ok := 1;
    END_CASE
    IF ok = 0 THEN
        RETURN;
    END_IF
END_IF
// Note: could use some const's here.
CASE INT_TO_DINT(line^.special) OF
    2:
        // TRIGGERS.
        // All from here to RETRIGGERS.
        // Open Door
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_OPEN);
        line^.special := 0;
    3:
        // Close Door
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_CLOSE);
        line^.special := 0;
    4:
        // Raise Door
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_NORMAL);
        line^.special := 0;
    5:
        // Raise Floor
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR);
        line^.special := 0;
    6:
        // Fast Ceiling Crush & Raise
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.FAST_CRUSH_AND_RAISE);
        line^.special := 0;
    8:
        // Build Stairs
        GVL_Doom.fbFloors.EV_BuildStairs(line, GVL_DoomC.BUILD8);
        line^.special := 0;
    10:
        // PlatDownWaitUp
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.DOWN_WAIT_UP_STAY, 0);
        line^.special := 0;
    12:
        // Light Turn On - brightest near
        GVL_Doom.fbLights.EV_LightTurnOn(line, 0);
        line^.special := 0;
    13:
        // Light Turn On 255
        GVL_Doom.fbLights.EV_LightTurnOn(line, 255);
        line^.special := 0;
    16:
        // Close Door 30
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_CLOSE30_THEN_OPEN);
        line^.special := 0;
    17:
        // Start Light Strobing
        GVL_Doom.fbLights.EV_StartLightStrobing(line);
        line^.special := 0;
    19:
        // Lower Floor
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR);
        line^.special := 0;
    22:
        // Raise floor to nearest height and change texture
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_TO_NEAREST_AND_CHANGE, 0);
        line^.special := 0;
    25:
        // Ceiling Crush and Raise
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.CRUSH_AND_RAISE);
        line^.special := 0;
    30:
        // Raise floor to shortest texture height
        // on either side of lines.
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_TO_TEXTURE);
        line^.special := 0;
    35:
        // Lights Very Dark
        GVL_Doom.fbLights.EV_LightTurnOn(line, 35);
        line^.special := 0;
    36:
        // Lower Floor (TURBO)
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.TURBO_LOWER);
        line^.special := 0;
    37:
        // LowerAndChange
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_AND_CHANGE);
        line^.special := 0;
    38:
        // Lower Floor To Lowest
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR_TO_LOWEST);
        line^.special := 0;
    39:
        // TELEPORT!
        GVL_Doom.fbTeleports.EV_Teleport(line, side, thing);
        line^.special := 0;
    40:
        // RaiseCeilingLowerFloor
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.RAISE_TO_HIGHEST);
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR_TO_LOWEST);
        line^.special := 0;
    44:
        // Ceiling Crush
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.LOWER_AND_CRUSH);
        line^.special := 0;
    52:
        // EXIT!
        GVL_Doom.fbGame.G_ExitLevel();
    53:
        // Perpetual Platform Raise
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.PERPETUAL_RAISE, 0);
        line^.special := 0;
    54:
        // Platform Stop
        GVL_Doom.fbLifts.EV_StopPlat(line);
        line^.special := 0;
    56:
        // Raise Floor Crush
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_CRUSH);
        line^.special := 0;
    57:
        // Ceiling Crush Stop
        GVL_Doom.fbCeilings.EV_CeilingCrushStop(line);
        line^.special := 0;
    58:
        // Raise Floor 24
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR24);
        line^.special := 0;
    59:
        // Raise Floor 24 And Change
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR24_AND_CHANGE);
        line^.special := 0;
    104:
        // Turn lights off in sector(tag)
        GVL_Doom.fbLights.EV_TurnTagLightsOff(line);
        line^.special := 0;
    108:
        // Blazing Door Raise (faster than TURBO!)
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_RAISE);
        line^.special := 0;
    109:
        // Blazing Door Open (faster than TURBO!)
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_OPEN);
        line^.special := 0;
    100:
        // Build Stairs Turbo 16
        GVL_Doom.fbFloors.EV_BuildStairs(line, GVL_DoomC.TURBO16);
        line^.special := 0;
    110:
        // Blazing Door Close (faster than TURBO!)
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_CLOSE);
        line^.special := 0;
    119:
        // Raise floor to nearest surr. floor
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TO_NEAREST);
        line^.special := 0;
    121:
        // Blazing PlatDownWaitUpStay
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.BLAZE_DWUS, 0);
        line^.special := 0;
    124:
        // Secret EXIT
        GVL_Doom.fbGame.G_SecretExitLevel();
    125:
        // TELEPORT MonsterONLY
        IF thing^.player = 0 THEN
            GVL_Doom.fbTeleports.EV_Teleport(line, side, thing);
            line^.special := 0;
        END_IF
    130:
        // Raise Floor Turbo
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TURBO);
        line^.special := 0;
    141:
        // Silent Ceiling Crush & Raise
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.SILENT_CRUSH_AND_RAISE);
        line^.special := 0;
    72:
        // RETRIGGERS.  All from here till end.
        // Ceiling Crush
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.LOWER_AND_CRUSH);
    73:
        // Ceiling Crush and Raise
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.CRUSH_AND_RAISE);
    74:
        // Ceiling Crush Stop
        GVL_Doom.fbCeilings.EV_CeilingCrushStop(line);
    75:
        // Close Door
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_CLOSE);
    76:
        // Close Door 30
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_CLOSE30_THEN_OPEN);
    77:
        // Fast Ceiling Crush & Raise
        GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.FAST_CRUSH_AND_RAISE);
    79:
        // Lights Very Dark
        GVL_Doom.fbLights.EV_LightTurnOn(line, 35);
    80:
        // Light Turn On - brightest near
        GVL_Doom.fbLights.EV_LightTurnOn(line, 0);
    81:
        // Light Turn On 255
        GVL_Doom.fbLights.EV_LightTurnOn(line, 255);
    82:
        // Lower Floor To Lowest
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR_TO_LOWEST);
    83:
        // Lower Floor
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR);
    84:
        // LowerAndChange
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_AND_CHANGE);
    86:
        // Open Door
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_OPEN);
    87:
        // Perpetual Platform Raise
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.PERPETUAL_RAISE, 0);
    88:
        // PlatDownWaitUp
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.DOWN_WAIT_UP_STAY, 0);
    89:
        // Platform Stop
        GVL_Doom.fbLifts.EV_StopPlat(line);
    90:
        // Raise Door
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_NORMAL);
    91:
        // Raise Floor
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR);
    92:
        // Raise Floor 24
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR24);
    93:
        // Raise Floor 24 And Change
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR24_AND_CHANGE);
    94:
        // Raise Floor Crush
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_CRUSH);
    95:
        // Raise floor to nearest height
        // and change texture.
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_TO_NEAREST_AND_CHANGE, 0);
    96:
        // Raise floor to shortest texture height
        // on either side of lines.
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_TO_TEXTURE);
    97:
        // TELEPORT!
        GVL_Doom.fbTeleports.EV_Teleport(line, side, thing);
    98:
        // Lower Floor (TURBO)
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.TURBO_LOWER);
    105:
        // Blazing Door Raise (faster than TURBO!)
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_RAISE);
    106:
        // Blazing Door Open (faster than TURBO!)
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_OPEN);
    107:
        // Blazing Door Close (faster than TURBO!)
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_CLOSE);
    120:
        // Blazing PlatDownWaitUpStay.
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.BLAZE_DWUS, 0);
    126:
        // TELEPORT MonsterONLY.
        IF thing^.player = 0 THEN
            GVL_Doom.fbTeleports.EV_Teleport(line, side, thing);
        END_IF
    128:
        // Raise To Nearest Floor
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TO_NEAREST);
    129:
        // Raise Floor Turbo
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TURBO);
END_CASE
''', None),
("method", "P_ShootSpecialLine", '''// P_ShootSpecialLine - IMPACT SPECIALS
// Called when a thing shoots a special line.
METHOD P_ShootSpecialLine
VAR_INPUT
    thing : POINTER TO mobj_t;
    line : POINTER TO line_t;
END_VAR
VAR
    ok : DINT;
END_VAR
''', '''// Impacts that other things can activate.
IF thing^.player = 0 THEN
    ok := 0;
    CASE INT_TO_DINT(line^.special) OF
        46:
            // OPEN DOOR IMPACT
            ok := 1;
    END_CASE
    IF ok = 0 THEN
        RETURN;
    END_IF
END_IF
CASE INT_TO_DINT(line^.special) OF
    24:
        // RAISE FLOOR
        GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR);
        GVL_Doom.fbSwitches.P_ChangeSwitchTexture(line, 0);
    46:
        // OPEN DOOR
        GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_OPEN);
        GVL_Doom.fbSwitches.P_ChangeSwitchTexture(line, 1);
    47:
        // RAISE FLOOR NEAR AND CHANGE
        GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_TO_NEAREST_AND_CHANGE, 0);
        GVL_Doom.fbSwitches.P_ChangeSwitchTexture(line, 0);
END_CASE
''', None),
("method", "P_PlayerInSpecialSector", '''// Called every tic frame
// that the player origin is in a special sector
METHOD P_PlayerInSpecialSector
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    sector : POINTER TO sector_t;
END_VAR
''', '''sector := player^.mo^.subsector^.sector;
// Falling, not all the way down yet?
IF player^.mo^.z <> sector^.floorheight THEN
    RETURN;
END_IF
// Has hitten ground.
CASE INT_TO_DINT(sector^.special) OF
    5:
        // HELLSLIME DAMAGE
        IF player^.arPowers[GVL_DoomC.PW_IRONFEET] = 0 THEN
            IF GVL_Doom.leveltime MOD 32 = 0 THEN
                GVL_Doom.fbDamage.P_DamageMobj(player^.mo, 0, 0, 10);
            END_IF
        END_IF
    7:
        // NUKAGE DAMAGE
        IF player^.arPowers[GVL_DoomC.PW_IRONFEET] = 0 THEN
            IF GVL_Doom.leveltime MOD 32 = 0 THEN
                GVL_Doom.fbDamage.P_DamageMobj(player^.mo, 0, 0, 5);
            END_IF
        END_IF
    16, 4:
        // SUPER HELLSLIME DAMAGE
        // STROBE HURT
        IF player^.arPowers[GVL_DoomC.PW_IRONFEET] = 0 OR_ELSE GVL_Doom.fbDice.P_Random() < 5 THEN
            IF GVL_Doom.leveltime MOD 32 = 0 THEN
                GVL_Doom.fbDamage.P_DamageMobj(player^.mo, 0, 0, 20);
            END_IF
        END_IF
    9:
        // SECRET SECTOR
        player^.secretcount := player^.secretcount + 1;
        sector^.special := 0;
    11:
        // EXIT SUPER DAMAGE! (for E1M8 finale)
        player^.cheats := player^.cheats AND NOT GVL_DoomC.CF_GODMODE;
        IF GVL_Doom.leveltime MOD 32 = 0 THEN
            GVL_Doom.fbDamage.P_DamageMobj(player^.mo, 0, 0, 20);
        END_IF
        IF player^.health <= 10 THEN
            GVL_Doom.fbGame.G_ExitLevel();
        END_IF
ELSE
    GVL_Doom.sError := 'P_PlayerInSpecialSector: unknown special';
    RETURN;
END_CASE
''', None),
("method", "P_UpdateSpecials", '''METHOD P_UpdateSpecials
VAR
    anim : POINTER TO anim_t;
    j : DINT;
    pic : DINT;
    i : DINT;
    line : POINTER TO line_t;
END_VAR
''', '''// LEVEL TIMER
IF GVL_Doom.xLevelTimer THEN
    GVL_Doom.levelTimeCount := GVL_Doom.levelTimeCount - 1;
    IF GVL_Doom.levelTimeCount = 0 THEN
        GVL_Doom.fbGame.G_ExitLevel();
    END_IF
END_IF
// ANIMATE FLATS AND TEXTURES GLOBALLY
FOR j := 0 TO GVL_Doom.numanims - 1 DO
    anim := ADR(GVL_Doom.arAnims[j]);
    FOR i := anim^.basepic TO anim^.basepic + anim^.numpics - 1 DO
        pic := anim^.basepic + (GVL_Doom.leveltime / anim^.speed + i) MOD anim^.numpics;
        IF anim^.xIstexture THEN
            GVL_Doom.arTexturetranslation[i] := pic;
        ELSE
            GVL_Doom.arFlattranslation[i] := pic;
        END_IF
    END_FOR
END_FOR
// ANIMATE LINE SPECIALS
FOR i := 0 TO INT_TO_DINT(GVL_Doom.numlinespecials) - 1 DO
    line := GVL_Doom.arLinespeciallist[i];
    CASE INT_TO_DINT(line^.special) OF
        48:
            // EFFECT FIRSTCOL SCROLL +
            GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].textureoffset := GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].textureoffset + GVL_DoomC.FRACUNIT;
    END_CASE
END_FOR
// DO BUTTONS
FOR i := 0 TO GVL_DoomC.MAXBUTTONS - 1 DO
    IF GVL_Doom.arButtonlist[i].btimer <> 0 THEN
        GVL_Doom.arButtonlist[i].btimer := GVL_Doom.arButtonlist[i].btimer - 1;
        IF GVL_Doom.arButtonlist[i].btimer = 0 THEN
            CASE GVL_Doom.arButtonlist[i].where OF
                0: // top
                    GVL_Doom.sides[INT_TO_DINT(GVL_Doom.arButtonlist[i].line^.arSidenum[0])].toptexture := DINT_TO_INT(GVL_Doom.arButtonlist[i].btexture);
                1: // middle
                    GVL_Doom.sides[INT_TO_DINT(GVL_Doom.arButtonlist[i].line^.arSidenum[0])].midtexture := DINT_TO_INT(GVL_Doom.arButtonlist[i].btexture);
                2: // bottom
                    GVL_Doom.sides[INT_TO_DINT(GVL_Doom.arButtonlist[i].line^.arSidenum[0])].bottomtexture := DINT_TO_INT(GVL_Doom.arButtonlist[i].btexture);
            END_CASE
            // Like the original: this sound comes from the middle of the map, not from the button
            GVL_Doom.fbSounds.S_StartSound(ADR(GVL_Doom.arButtonorg[i]), GVL_DoomC.SFX_SWTCHN);
            GVL_Doom.arButtonlist[i].btimer := 0;
            GVL_Doom.arButtonlist[i].line := 0;
        END_IF
    END_IF
END_FOR
''', None),
("method", "EV_DoDonut", '''// Special Stuff that can not be categorized
METHOD EV_DoDonut : DINT
VAR_INPUT
    line : POINTER TO line_t;
END_VAR
VAR
    s1 : POINTER TO sector_t;
    s2 : POINTER TO sector_t;
    s3 : POINTER TO sector_t;
    secnum : DINT;
    rtn : DINT;
    i : DINT;
    floor : POINTER TO floormove_t;
    s3_floorheight : DINT;
    s3_floorpic : INT;
END_VAR
''', '''secnum := -1;
rtn := 0;
WHILE TRUE DO
    secnum := P_FindSectorFromLineTag(line, secnum);
    IF NOT (secnum >= 0) THEN
        EXIT;
    END_IF
    s1 := ADR(GVL_Doom.sectors[secnum]);
    // ALREADY MOVING?  IF SO, KEEP GOING...
    IF s1^.specialdata <> 0 THEN
        CONTINUE;
    END_IF
    rtn := 1;
    s2 := getNextSector(s1^.lines[0], s1);
    // Vanilla Doom does not check if the linedef is one sided.  The
    // game does not crash, but reads invalid memory and causes the
    // DOSbox prints a warning about an invalid memory access.
    // I'm not sure exactly what invalid memory is being read.  This
    // isn't something that should be done, anyway.
    // Just print a warning and return.
    IF s2 = 0 THEN
        EXIT;
    END_IF
    i := 0;
    WHILE i < s2^.linecount DO
        s3 := s2^.lines[i]^.backsector;
        IF s3 = s1 THEN
            i := i + 1;
            CONTINUE;
        END_IF
        IF s3 = 0 THEN
            // no sector there: vanilla DOOM read the wrong memory
            s3_floorheight := 0;
            s3_floorpic := 22;
        ELSE
            s3_floorheight := s3^.floorheight;
            s3_floorpic := s3^.floorpic;
        END_IF
        // Spawn rising slime
        GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(floormove_t)));
        floor := ADR(GVL_Doom.pTaken^);
        GVL_Doom.fbThinkers.P_AddThinker(ADR(floor^.thinker));
        s2^.specialdata := ADR(floor^);
        floor^.thinker.func := GVL_DoomC.F_T_MOVE_FLOOR;
        floor^.kind := GVL_DoomC.DONUT_RAISE;
        floor^.xCrush := FALSE;
        floor^.direction := 1;
        floor^.sector := s2;
        floor^.speed := GVL_DoomC.FLOORSPEED / 2;
        floor^.texture := s3_floorpic;
        floor^.newspecial := 0;
        floor^.floordestheight := s3_floorheight;
        // Spawn lowering donut-hole
        GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(floormove_t)));
        floor := ADR(GVL_Doom.pTaken^);
        GVL_Doom.fbThinkers.P_AddThinker(ADR(floor^.thinker));
        s1^.specialdata := ADR(floor^);
        floor^.thinker.func := GVL_DoomC.F_T_MOVE_FLOOR;
        floor^.kind := GVL_DoomC.LOWER_FLOOR;
        floor^.xCrush := FALSE;
        floor^.direction := -1;
        floor^.sector := s1;
        floor^.speed := GVL_DoomC.FLOORSPEED / 2;
        floor^.floordestheight := s3_floorheight;
        EXIT;
        i := i + 1;
    END_WHILE
END_WHILE
EV_DoDonut := rtn;
''', "DINT"),
("method", "P_SpawnSpecials", '''// Parses command line parameters.
METHOD P_SpawnSpecials
VAR
    sector : POINTER TO sector_t;
    i : DINT;
END_VAR
''', '''// See if -TIMER was specified.
IF GVL_Doom.timelimit > 0 AND_THEN GVL_Doom.deathmatch <> 0 THEN
    GVL_Doom.xLevelTimer := TRUE;
    GVL_Doom.levelTimeCount := GVL_Doom.timelimit * 60 * GVL_DoomC.TICRATE;
ELSE
    GVL_Doom.xLevelTimer := FALSE;
END_IF
// Init special SECTORs.
sector := GVL_Doom.sectors;
i := 0;
WHILE i < GVL_Doom.numsectors DO
    IF sector^.special = 0 THEN
        i := i + 1;
        sector := ADR(sector[1]);
        CONTINUE;
    END_IF
    CASE INT_TO_DINT(sector^.special) OF
        1:
            // FLICKERING LIGHTS
            GVL_Doom.fbLights.P_SpawnLightFlash(sector);
        2:
            // STROBE FAST
            GVL_Doom.fbLights.P_SpawnStrobeFlash(sector, GVL_DoomC.FASTDARK, 0);
        3:
            // STROBE SLOW
            GVL_Doom.fbLights.P_SpawnStrobeFlash(sector, GVL_DoomC.SLOWDARK, 0);
        4:
            // STROBE FAST/DEATH SLIME
            GVL_Doom.fbLights.P_SpawnStrobeFlash(sector, GVL_DoomC.FASTDARK, 0);
            sector^.special := 4;
        8:
            // GLOWING LIGHT
            GVL_Doom.fbLights.P_SpawnGlowingLight(sector);
        9:
            // SECRET SECTOR
            GVL_Doom.totalsecret := GVL_Doom.totalsecret + 1;
        10:
            // DOOR CLOSE IN 30 SECONDS
            GVL_Doom.fbDoors.P_SpawnDoorCloseIn30(sector);
        12:
            // SYNC STROBE SLOW
            GVL_Doom.fbLights.P_SpawnStrobeFlash(sector, GVL_DoomC.SLOWDARK, 1);
        13:
            // SYNC STROBE FAST
            GVL_Doom.fbLights.P_SpawnStrobeFlash(sector, GVL_DoomC.FASTDARK, 1);
        14:
            // DOOR RAISE IN 5 MINUTES
            GVL_Doom.fbDoors.P_SpawnDoorRaiseIn5Mins(sector, i);
        17:
            GVL_Doom.fbLights.P_SpawnFireFlicker(sector);
    END_CASE
    i := i + 1;
    sector := ADR(sector[1]);
END_WHILE
// Init line EFFECTs
GVL_Doom.numlinespecials := 0;
FOR i := 0 TO GVL_Doom.numlines - 1 DO
    CASE INT_TO_DINT(GVL_Doom.lines[i].special) OF
        48:
            IF INT_TO_DINT(GVL_Doom.numlinespecials) >= GVL_DoomC.MAXLINEANIMS THEN
                GVL_Doom.sError := 'Too many scrolling wall linedefs! (Vanilla limit is 64)';
                RETURN;
            END_IF
            // EFFECT FIRSTCOL SCROLL+
            GVL_Doom.arLinespeciallist[INT_TO_DINT(GVL_Doom.numlinespecials)] := ADR(GVL_Doom.lines[i]);
            GVL_Doom.numlinespecials := DINT_TO_INT(INT_TO_DINT(GVL_Doom.numlinespecials) + 1);
    END_CASE
END_FOR
// Init other misc stuff
FOR i := 0 TO GVL_DoomC.MAXCEILINGS - 1 DO
    GVL_Doom.arActiveceilings[i] := 0;
END_FOR
FOR i := 0 TO GVL_DoomC.MAXPLATS - 1 DO
    GVL_Doom.arActiveplats[i] := 0;
END_FOR
FOR i := 0 TO GVL_DoomC.MAXBUTTONS - 1 DO
    GVL_Doom.arButtonlist[i].btimer := 0;
    GVL_Doom.arButtonlist[i].line := 0;
END_FOR
''', None),
("fb", "FB_DoomSwitches", '''// Switches and buttons.
// Translated from id Software's p_switch.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomSwitches
''', '''
''', None),
("method", "P_InitSwitchList", '''// Only called at game initialization.
METHOD P_InitSwitchList
VAR
    i : DINT;
    index : DINT;
    episode : DINT;
    nT1 : DINT;
    nT2 : DINT;
END_VAR
''', '''episode := 1;
IF GVL_Doom.gamemode = GVL_DoomC.REGISTERED OR_ELSE GVL_Doom.gamemode = GVL_DoomC.RETAIL THEN
    episode := 2;
ELSIF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    episode := 3;
END_IF
index := 0;
i := 0;
WHILE i < GVL_DoomC.MAXSWITCHES DO
    IF GVL_Doom.arAlphSwitchList[i].episode = 0 THEN
        GVL_Doom.numswitches := index / 2;
        GVL_Doom.arSwitchlist[index] := -1;
        EXIT;
    END_IF
    IF INT_TO_DINT(GVL_Doom.arAlphSwitchList[i].episode) <= episode THEN
        // UNUSED - debug?
        nT1 := index;
        index := index + 1;
        GVL_Doom.arSwitchlist[nT1] := GVL_Doom.fbFiles.R_TextureNumForName(GVL_Doom.arAlphSwitchList[i].name1);
        nT2 := index;
        index := index + 1;
        GVL_Doom.arSwitchlist[nT2] := GVL_Doom.fbFiles.R_TextureNumForName(GVL_Doom.arAlphSwitchList[i].name2);
    END_IF
    i := i + 1;
END_WHILE
''', None),
("method", "P_StartButton", '''// Start a button counting down till it turns off.
METHOD P_StartButton
VAR_INPUT
    line : POINTER TO line_t;
    w : DINT;
    texture : DINT;
    time1 : DINT;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''// See if button is already pressed
FOR i := 0 TO GVL_DoomC.MAXBUTTONS - 1 DO
    IF GVL_Doom.arButtonlist[i].btimer <> 0 AND_THEN GVL_Doom.arButtonlist[i].line = line THEN
        RETURN;
    END_IF
END_FOR
FOR i := 0 TO GVL_DoomC.MAXBUTTONS - 1 DO
    IF GVL_Doom.arButtonlist[i].btimer = 0 THEN
        GVL_Doom.arButtonlist[i].line := line;
        GVL_Doom.arButtonlist[i].where := w;
        GVL_Doom.arButtonlist[i].btexture := texture;
        GVL_Doom.arButtonlist[i].btimer := time1;
        RETURN;
    END_IF
END_FOR
GVL_Doom.sError := 'P_StartButton: no button slots left!';
''', None),
("method", "P_ChangeSwitchTexture", '''// Function that changes wall texture.
// Tell it if switch is ok to use again (1=yes, it's a button).
METHOD P_ChangeSwitchTexture
VAR_INPUT
    line : POINTER TO line_t;
    useAgain : DINT;
END_VAR
VAR
    texTop : DINT;
    texMid : DINT;
    texBot : DINT;
    i : DINT;
    sound : DINT;
    pFrom : POINTER TO degenmobj_t;
END_VAR
''', '''IF useAgain = 0 THEN
    line^.special := 0;
END_IF
texTop := INT_TO_DINT(GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].toptexture);
texMid := INT_TO_DINT(GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].midtexture);
texBot := INT_TO_DINT(GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].bottomtexture);
sound := GVL_DoomC.SFX_SWTCHN;
// EXIT SWITCH?
IF INT_TO_DINT(line^.special) = 11 THEN
    sound := GVL_DoomC.SFX_SWTCHX;
END_IF
// Like the original: the sound comes from the first button that is still pressed, or from everywhere
pFrom := 0;
IF GVL_Doom.arButtonlist[0].line <> 0 THEN
    pFrom := ADR(GVL_Doom.arButtonlist[0].line^.frontsector^.soundorg);
END_IF
FOR i := 0 TO GVL_Doom.numswitches * 2 - 1 DO
    IF GVL_Doom.arSwitchlist[i] = texTop THEN
        GVL_Doom.fbSounds.S_StartSound(pFrom, sound);
        GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].toptexture := DINT_TO_INT(GVL_Doom.arSwitchlist[DWORD_TO_DINT(DINT_TO_DWORD(i) XOR 1)]);
        IF useAgain <> 0 THEN
            P_StartButton(line, GVL_DoomC.TOP, GVL_Doom.arSwitchlist[i], GVL_DoomC.BUTTONTIME);
        END_IF
        RETURN;
    ELSE
        IF GVL_Doom.arSwitchlist[i] = texMid THEN
            GVL_Doom.fbSounds.S_StartSound(pFrom, sound);
            GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].midtexture := DINT_TO_INT(GVL_Doom.arSwitchlist[DWORD_TO_DINT(DINT_TO_DWORD(i) XOR 1)]);
            IF useAgain <> 0 THEN
                P_StartButton(line, GVL_DoomC.MIDDLE, GVL_Doom.arSwitchlist[i], GVL_DoomC.BUTTONTIME);
            END_IF
            RETURN;
        ELSE
            IF GVL_Doom.arSwitchlist[i] = texBot THEN
                GVL_Doom.fbSounds.S_StartSound(pFrom, sound);
                GVL_Doom.sides[INT_TO_DINT(line^.arSidenum[0])].bottomtexture := DINT_TO_INT(GVL_Doom.arSwitchlist[DWORD_TO_DINT(DINT_TO_DWORD(i) XOR 1)]);
                IF useAgain <> 0 THEN
                    P_StartButton(line, GVL_DoomC.BOTTOM, GVL_Doom.arSwitchlist[i], GVL_DoomC.BUTTONTIME);
                END_IF
                RETURN;
            END_IF
        END_IF
    END_IF
END_FOR
''', None),
("method", "P_UseSpecialLine", '''// Called when a thing uses a special line.
// Only the front sides of lines are usable.
METHOD P_UseSpecialLine : BOOL
VAR_INPUT
    thing : POINTER TO mobj_t;
    line : POINTER TO line_t;
    side : DINT;
END_VAR
''', '''// Err...
// Use the back sides of VERY SPECIAL lines...
IF side <> 0 THEN
    CASE INT_TO_DINT(line^.special) OF
        124:
            ;
    ELSE
        // Sliding door open&close
        // UNUSED?
        P_UseSpecialLine := FALSE;
        RETURN;
    END_CASE
END_IF
// Switches that other things can activate.
IF thing^.player = 0 THEN
    // never open secret doors
    IF (line^.flags AND GVL_DoomC.ML_SECRET) <> 0 THEN
        P_UseSpecialLine := FALSE;
        RETURN;
    END_IF
    CASE INT_TO_DINT(line^.special) OF
        1, 32, 33, 34:
            ;
    ELSE
        // MANUAL DOOR RAISE
        // MANUAL BLUE
        // MANUAL RED
        // MANUAL YELLOW
        P_UseSpecialLine := FALSE;
        RETURN;
    END_CASE
END_IF
// do something
CASE INT_TO_DINT(line^.special) OF
    1, 26, 27, 28, 31, 32, 33, 34, 117, 118:
        // MANUALS
        // Vertical Door
        // Blue Door/Locked
        // Yellow Door /Locked
        // Red Door /Locked
        // Manual door open
        // Blue locked door open
        // Red locked door open
        // Yellow locked door open
        // Blazing door raise
        // Blazing door open
        GVL_Doom.fbDoors.EV_VerticalDoor(line, thing);
    7:
        // UNUSED - Door Slide Open&Close
        // case 124:
        // EV_SlidingDoor (line, thing);
        // break;
        // SWITCHES
        // Build Stairs
        IF GVL_Doom.fbFloors.EV_BuildStairs(line, GVL_DoomC.BUILD8) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    9:
        // Change Donut
        IF GVL_Doom.fbSpecials.EV_DoDonut(line) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    11:
        // Exit level
        P_ChangeSwitchTexture(line, 0);
        GVL_Doom.fbGame.G_ExitLevel();
    14:
        // Raise Floor 32 and change texture
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_AND_CHANGE, 32) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    15:
        // Raise Floor 24 and change texture
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_AND_CHANGE, 24) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    18:
        // Raise Floor to next highest floor
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TO_NEAREST) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    20:
        // Raise Plat next highest floor and change texture
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_TO_NEAREST_AND_CHANGE, 0) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    21:
        // PlatDownWaitUpStay
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.DOWN_WAIT_UP_STAY, 0) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    23:
        // Lower Floor to Lowest
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR_TO_LOWEST) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    29:
        // Raise Door
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_NORMAL) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    41:
        // Lower Ceiling to Floor
        IF GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.LOWER_TO_FLOOR) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    71:
        // Turbo Lower Floor
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.TURBO_LOWER) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    49:
        // Ceiling Crush And Raise
        IF GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.CRUSH_AND_RAISE) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    50:
        // Close Door
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_CLOSE) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    51:
        // Secret EXIT
        P_ChangeSwitchTexture(line, 0);
        GVL_Doom.fbGame.G_SecretExitLevel();
    55:
        // Raise Floor Crush
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_CRUSH) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    101:
        // Raise Floor
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    102:
        // Lower Floor to Surrounding floor height
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    103:
        // Open Door
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_OPEN) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    111:
        // Blazing Door Raise (faster than TURBO!)
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_RAISE) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    112:
        // Blazing Door Open (faster than TURBO!)
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_OPEN) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    113:
        // Blazing Door Close (faster than TURBO!)
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_CLOSE) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    122:
        // Blazing PlatDownWaitUpStay
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.BLAZE_DWUS, 0) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    127:
        // Build Stairs Turbo 16
        IF GVL_Doom.fbFloors.EV_BuildStairs(line, GVL_DoomC.TURBO16) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    131:
        // Raise Floor Turbo
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TURBO) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    133, 135, 137:
        // BlzOpenDoor BLUE
        // BlzOpenDoor RED
        // BlzOpenDoor YELLOW
        IF GVL_Doom.fbDoors.EV_DoLockedDoor(line, GVL_DoomC.VLD_BLAZE_OPEN, thing) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    140:
        // Raise Floor 512
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR512) <> 0 THEN
            P_ChangeSwitchTexture(line, 0);
        END_IF
    42:
        // BUTTONS
        // Close Door
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_CLOSE) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    43:
        // Lower Ceiling to Floor
        IF GVL_Doom.fbCeilings.EV_DoCeiling(line, GVL_DoomC.LOWER_TO_FLOOR) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    45:
        // Lower Floor to Surrounding floor height
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    60:
        // Lower Floor to Lowest
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.LOWER_FLOOR_TO_LOWEST) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    61:
        // Open Door
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_OPEN) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    62:
        // PlatDownWaitUpStay
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.DOWN_WAIT_UP_STAY, 1) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    63:
        // Raise Door
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_NORMAL) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    64:
        // Raise Floor to ceiling
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    66:
        // Raise Floor 24 and change texture
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_AND_CHANGE, 24) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    67:
        // Raise Floor 32 and change texture
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_AND_CHANGE, 32) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    65:
        // Raise Floor Crush
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_CRUSH) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    68:
        // Raise Plat to next highest floor and change texture
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.RAISE_TO_NEAREST_AND_CHANGE, 0) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    69:
        // Raise Floor to next highest floor
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TO_NEAREST) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    70:
        // Turbo Lower Floor
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.TURBO_LOWER) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    114:
        // Blazing Door Raise (faster than TURBO!)
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_RAISE) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    115:
        // Blazing Door Open (faster than TURBO!)
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_OPEN) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    116:
        // Blazing Door Close (faster than TURBO!)
        IF GVL_Doom.fbDoors.EV_DoDoor(line, GVL_DoomC.VLD_BLAZE_CLOSE) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    123:
        // Blazing PlatDownWaitUpStay
        IF GVL_Doom.fbLifts.EV_DoPlat(line, GVL_DoomC.BLAZE_DWUS, 0) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    132:
        // Raise Floor Turbo
        IF GVL_Doom.fbFloors.EV_DoFloor(line, GVL_DoomC.RAISE_FLOOR_TURBO) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    99, 134, 136:
        // BlzOpenDoor BLUE
        // BlzOpenDoor RED
        // BlzOpenDoor YELLOW
        IF GVL_Doom.fbDoors.EV_DoLockedDoor(line, GVL_DoomC.VLD_BLAZE_OPEN, thing) <> 0 THEN
            P_ChangeSwitchTexture(line, 1);
        END_IF
    138:
        // Light Turn On
        GVL_Doom.fbLights.EV_LightTurnOn(line, 255);
        P_ChangeSwitchTexture(line, 1);
    139:
        // Light Turn Off
        GVL_Doom.fbLights.EV_LightTurnOn(line, 35);
        P_ChangeSwitchTexture(line, 1);
END_CASE
P_UseSpecialLine := TRUE;
''', "BOOL"),
("fb", "FB_DoomTeleports", '''// Teleporters.
// Translated from id Software's p_telept.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomTeleports
''', '''
''', None),
("method", "EV_Teleport", '''// TELEPORTATION
METHOD EV_Teleport : DINT
VAR_INPUT
    line : POINTER TO line_t;
    side : DINT;
    thing : POINTER TO mobj_t;
END_VAR
VAR
    i : DINT;
    tag : DINT;
    m : POINTER TO mobj_t;
    fog : POINTER TO mobj_t;
    an : DWORD;
    thinker : POINTER TO thinker_t;
    sector : POINTER TO sector_t;
    oldx : DINT;
    oldy : DINT;
    oldz : DINT;
END_VAR
''', '''// don't teleport missiles
IF (thing^.flags AND GVL_DoomC.MF_MISSILE) <> 0 THEN
    EV_Teleport := 0;
    RETURN;
END_IF
// Don't teleport if hit back of line,
// so you can get out of teleporter.
IF side = 1 THEN
    EV_Teleport := 0;
    RETURN;
END_IF
tag := INT_TO_DINT(line^.tag);
FOR i := 0 TO GVL_Doom.numsectors - 1 DO
    IF INT_TO_DINT(GVL_Doom.sectors[i].tag) = tag THEN
        thinker := GVL_Doom.thinkercap.next;
        thinker := GVL_Doom.thinkercap.next;
        WHILE thinker <> ADR(GVL_Doom.thinkercap) DO
            // not a mobj
            IF thinker^.func <> GVL_DoomC.F_P_MOBJ_THINKER THEN
                thinker := thinker^.next;
                CONTINUE;
            END_IF
            m := ADR(thinker^);
            // not a teleportman
            IF m^.kind <> GVL_DoomC.MT_TELEPORTMAN THEN
                thinker := thinker^.next;
                CONTINUE;
            END_IF
            sector := m^.subsector^.sector;
            // wrong sector
            IF sector^.nIndex <> i THEN
                thinker := thinker^.next;
                CONTINUE;
            END_IF
            oldx := thing^.x;
            oldy := thing^.y;
            oldz := thing^.z;
            IF NOT GVL_Doom.fbMoves.P_TeleportMove(thing, m^.x, m^.y) THEN
                EV_Teleport := 0;
                RETURN;
            END_IF
            // The first Final Doom executable does not set thing->z
            // when teleporting. This quirk is unique to this
            // particular version; the later version included in
            // some versions of the Id Anthology fixed this.
            IF GVL_Doom.gameversion <> GVL_DoomC.EXE_FINAL THEN
                thing^.z := thing^.floorz;
            END_IF
            IF thing^.player <> 0 THEN
                thing^.player^.viewz := thing^.z + thing^.player^.viewheight;
            END_IF
            // spawn teleport fog at source and destination
            fog := GVL_Doom.fbThings.P_SpawnMobj(oldx, oldy, oldz, GVL_DoomC.MT_TFOG);
            GVL_Doom.fbSounds.S_StartSound(ADR(fog^), GVL_DoomC.SFX_TELEPT);
            an := SHR(m^.angle, GVL_DoomC.ANGLETOFINESHIFT);
            fog := GVL_Doom.fbThings.P_SpawnMobj(m^.x + 20 * GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(an)], m^.y + 20 * GVL_Doom.arFinesine[DWORD_TO_DINT(an)], thing^.z, GVL_DoomC.MT_TFOG);
            // emit sound, where?
            GVL_Doom.fbSounds.S_StartSound(ADR(fog^), GVL_DoomC.SFX_TELEPT);
            // don't move for a bit
            IF thing^.player <> 0 THEN
                thing^.reactiontime := 18;
            END_IF
            thing^.angle := m^.angle;
            thing^.momz := 0;
            thing^.momy := thing^.momz;
            thing^.momx := thing^.momy;
            EV_Teleport := 1;
            RETURN;
            thinker := thinker^.next;
        END_WHILE
    END_IF
END_FOR
EV_Teleport := 0;
''', "DINT"),
("fb", "FB_DoomThings", '''// Things: monsters, items, shots and the players on the map.
// Translated from id Software's p_mobj.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomThings
''', '''
''', None),
("method", "P_SetMobjState", '''{attribute 'estimated-stack-usage' := '8000'}
METHOD P_SetMobjState : BOOL
VAR_INPUT
    mobj : POINTER TO mobj_t;
    state : DINT;
END_VAR
VAR
    st1 : POINTER TO state_t;
END_VAR
''', '''REPEAT
    IF state = GVL_DoomC.S_NULL THEN
        mobj^.state := 0;
        P_RemoveMobj(mobj);
        P_SetMobjState := FALSE;
        RETURN;
    END_IF
    st1 := ADR(GVL_Doom.arStates[state]);
    mobj^.state := st1;
    mobj^.tics := st1^.tics;
    mobj^.sprite := st1^.sprite;
    mobj^.frame := st1^.frame;
    // Modified handling.
    // Call action functions when the state is set
    IF st1^.act <> 0 THEN
        GVL_Doom.fbActions.Run(st1^.act, mobj);
    END_IF
    state := st1^.nextstate;
UNTIL NOT (mobj^.tics = 0)
END_REPEAT
P_SetMobjState := TRUE;
''', "BOOL"),
("method", "P_ExplodeMissile", '''METHOD P_ExplodeMissile
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
''', '''mo^.momz := 0;
mo^.momy := mo^.momz;
mo^.momx := mo^.momy;
P_SetMobjState(mo, GVL_Doom.arMobjinfo[mo^.kind].deathstate);
mo^.tics := mo^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3);
IF mo^.tics < 1 THEN
    mo^.tics := 1;
END_IF
mo^.flags := mo^.flags AND NOT GVL_DoomC.MF_MISSILE;
IF mo^.info^.deathsound <> 0 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(mo^), mo^.info^.deathsound);
END_IF
''', None),
("method", "P_XYMovement", '''METHOD P_XYMovement
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    ptryx : DINT;
    ptryy : DINT;
    player : POINTER TO player_t;
    xmove : DINT;
    ymove : DINT;
END_VAR
''', '''IF mo^.momx = 0 AND_THEN mo^.momy = 0 THEN
    IF (mo^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
        // the skull slammed into something
        mo^.flags := mo^.flags AND NOT GVL_DoomC.MF_SKULLFLY;
        mo^.momz := 0;
        mo^.momy := mo^.momz;
        mo^.momx := mo^.momy;
        P_SetMobjState(mo, mo^.info^.spawnstate);
    END_IF
    RETURN;
END_IF
player := mo^.player;
IF mo^.momx > GVL_DoomC.MAXMOVE THEN
    mo^.momx := GVL_DoomC.MAXMOVE;
ELSIF mo^.momx < -GVL_DoomC.MAXMOVE THEN
    mo^.momx := -GVL_DoomC.MAXMOVE;
END_IF
IF mo^.momy > GVL_DoomC.MAXMOVE THEN
    mo^.momy := GVL_DoomC.MAXMOVE;
ELSIF mo^.momy < -GVL_DoomC.MAXMOVE THEN
    mo^.momy := -GVL_DoomC.MAXMOVE;
END_IF
xmove := mo^.momx;
ymove := mo^.momy;
REPEAT
    IF xmove > GVL_DoomC.MAXMOVE / 2 OR_ELSE ymove > GVL_DoomC.MAXMOVE / 2 THEN
        ptryx := mo^.x + xmove / 2;
        ptryy := mo^.y + ymove / 2;
        xmove := DoomShr(xmove, 1);
        ymove := DoomShr(ymove, 1);
    ELSE
        ptryx := mo^.x + xmove;
        ptryy := mo^.y + ymove;
        ymove := 0;
        xmove := ymove;
    END_IF
    IF NOT GVL_Doom.fbMoves.P_TryMove(mo, ptryx, ptryy) THEN
        // blocked move
        IF mo^.player <> 0 THEN
            // try to slide along it
            GVL_Doom.fbMoves.P_SlideMove(mo);
        ELSIF (mo^.flags AND GVL_DoomC.MF_MISSILE) <> 0 THEN
            // explode a missile
            IF GVL_Doom.ceilingline <> 0 AND_THEN GVL_Doom.ceilingline^.backsector <> 0 AND_THEN INT_TO_DINT(GVL_Doom.ceilingline^.backsector^.ceilingpic) = GVL_Doom.skyflatnum THEN
                // Hack to prevent missiles exploding
                // against the sky.
                // Does not handle sky floors.
                P_RemoveMobj(mo);
                RETURN;
            END_IF
            P_ExplodeMissile(mo);
        ELSE
            mo^.momy := 0;
            mo^.momx := mo^.momy;
        END_IF
    END_IF
UNTIL NOT (xmove <> 0 OR_ELSE ymove <> 0)
END_REPEAT
// slow down
IF player <> 0 AND_THEN (player^.cheats AND GVL_DoomC.CF_NOMOMENTUM) <> 0 THEN
    // debug option for no sliding at all
    mo^.momy := 0;
    mo^.momx := mo^.momy;
    RETURN;
END_IF
IF (mo^.flags AND (GVL_DoomC.MF_MISSILE OR GVL_DoomC.MF_SKULLFLY)) <> 0 THEN
    // no friction for missiles ever
    RETURN;
END_IF
IF mo^.z > mo^.floorz THEN
    // no friction when airborne
    RETURN;
END_IF
IF (mo^.flags AND GVL_DoomC.MF_CORPSE) <> 0 THEN
    // do not stop sliding
    // if halfway off a step with some momentum
    IF mo^.momx > GVL_DoomC.FRACUNIT / 4 OR_ELSE mo^.momx < -16384 OR_ELSE mo^.momy > GVL_DoomC.FRACUNIT / 4 OR_ELSE mo^.momy < -16384 THEN
        IF mo^.floorz <> mo^.subsector^.sector^.floorheight THEN
            RETURN;
        END_IF
    END_IF
END_IF
IF mo^.momx > -GVL_DoomC.STOPSPEED AND_THEN mo^.momx < GVL_DoomC.STOPSPEED AND_THEN mo^.momy > -GVL_DoomC.STOPSPEED AND_THEN mo^.momy < GVL_DoomC.STOPSPEED AND_THEN (player = 0 OR_ELSE (SINT_TO_DINT(player^.cmd.forwardmove) = 0 AND_THEN SINT_TO_DINT(player^.cmd.sidemove) = 0)) THEN
    // if in a walking frame, stop moving
    IF player <> 0 AND_THEN DINT_TO_DWORD(player^.mo^.state^.nIndex - GVL_DoomC.S_PLAY_RUN1) < 4 THEN
        P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY);
    END_IF
    mo^.momx := 0;
    mo^.momy := 0;
ELSE
    mo^.momx := DoomMul(mo^.momx, GVL_DoomC.FRICTION);
    mo^.momy := DoomMul(mo^.momy, GVL_DoomC.FRICTION);
END_IF
''', None),
("method", "P_ZMovement", '''METHOD P_ZMovement
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    dist : DINT;
    delta : DINT;
    correct_lost_soul_bounce : DINT;
END_VAR
''', '''// check for smooth step up
IF mo^.player <> 0 AND_THEN mo^.z < mo^.floorz THEN
    mo^.player^.viewheight := mo^.player^.viewheight - (mo^.floorz - mo^.z);
    mo^.player^.deltaviewheight := DoomShr(GVL_DoomC.VIEWHEIGHT - mo^.player^.viewheight, 3);
END_IF
// adjust height
mo^.z := mo^.z + mo^.momz;
IF (mo^.flags AND GVL_DoomC.MF_FLOAT) <> 0 AND_THEN mo^.target <> 0 THEN
    // float down towards target if too close
    IF (mo^.flags AND GVL_DoomC.MF_SKULLFLY) = 0 AND_THEN (mo^.flags AND GVL_DoomC.MF_INFLOAT) = 0 THEN
        dist := GVL_Doom.fbGeometry.P_AproxDistance(mo^.x - mo^.target^.x, mo^.y - mo^.target^.y);
        delta := mo^.target^.z + DoomShr(mo^.height, 1) - mo^.z;
        IF delta < 0 AND_THEN dist < -(delta * 3) THEN
            mo^.z := mo^.z - GVL_DoomC.FLOATSPEED;
        ELSIF delta > 0 AND_THEN dist < delta * 3 THEN
            mo^.z := mo^.z + GVL_DoomC.FLOATSPEED;
        END_IF
    END_IF
END_IF
// clip movement
IF mo^.z <= mo^.floorz THEN
    // hit the floor
    // Note (id):
    // somebody left this after the setting momz to 0,
    // kinda useless there.
    // cph - This was the a bug in the linuxdoom-1.10 source which
    // caused it not to sync Doom 2 v1.9 demos. Someone
    // added the above comment and moved up the following code. So
    // demos would desync in close lost soul fights.
    // Note that this only applies to original Doom 1 or Doom2 demos - not
    // Final Doom and Ultimate Doom.  So we test demo_compatibility *and*
    // gamemission. (Note we assume that Doom1 is always Ult Doom, which
    // seems to hold for most published demos.)
    // fraggle - cph got the logic here slightly wrong.  There are three
    // versions of Doom 1.9:
    // * The version used in registered doom 1.9 + doom2 - no bounce
    // * The version used in ultimate doom - has bounce
    // * The version used in final doom - has bounce
    // So we need to check that this is either retail or commercial
    // (but not doom2)
    correct_lost_soul_bounce := BOOL_TO_DINT(GVL_Doom.gameversion >= GVL_DoomC.EXE_ULTIMATE);
    IF correct_lost_soul_bounce <> 0 AND_THEN (mo^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
        // the skull slammed into something
        mo^.momz := -mo^.momz;
    END_IF
    IF mo^.momz < 0 THEN
        IF mo^.player <> 0 AND_THEN mo^.momz < -524288 THEN
            // Squat down.
            // Decrease viewheight for a moment
            // after hitting the ground (hard),
            // and utter appropriate sound.
            mo^.player^.deltaviewheight := DoomShr(mo^.momz, 3);
            GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_OOF);
        END_IF
        mo^.momz := 0;
    END_IF
    mo^.z := mo^.floorz;
    // cph 2001/05/26 -
    // See lost soul bouncing comment above. We need this here for bug
    // compatibility with original Doom2 v1.9 - if a soul is charging and
    // hit by a raising floor this incorrectly reverses its Y momentum.
    IF correct_lost_soul_bounce = 0 AND_THEN (mo^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
        mo^.momz := -mo^.momz;
    END_IF
    IF (mo^.flags AND GVL_DoomC.MF_MISSILE) <> 0 AND_THEN (mo^.flags AND GVL_DoomC.MF_NOCLIP) = 0 THEN
        P_ExplodeMissile(mo);
        RETURN;
    END_IF
ELSIF (mo^.flags AND GVL_DoomC.MF_NOGRAVITY) = 0 THEN
    IF mo^.momz = 0 THEN
        mo^.momz := -131072;
    ELSE
        mo^.momz := mo^.momz - GVL_DoomC.GRAVITY;
    END_IF
END_IF
IF mo^.z + mo^.height > mo^.ceilingz THEN
    // hit the ceiling
    IF mo^.momz > 0 THEN
        mo^.momz := 0;
    END_IF
    mo^.z := mo^.ceilingz - mo^.height;
    IF (mo^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
        // the skull slammed into something
        mo^.momz := -mo^.momz;
    END_IF
    IF (mo^.flags AND GVL_DoomC.MF_MISSILE) <> 0 AND_THEN (mo^.flags AND GVL_DoomC.MF_NOCLIP) = 0 THEN
        P_ExplodeMissile(mo);
        RETURN;
    END_IF
END_IF
''', None),
("method", "P_NightmareRespawn", '''METHOD P_NightmareRespawn
VAR_INPUT
    mobj : POINTER TO mobj_t;
END_VAR
VAR
    x : DINT;
    y : DINT;
    z : DINT;
    ss : POINTER TO subsector_t;
    mo : POINTER TO mobj_t;
    mthing : POINTER TO mapthing_t;
END_VAR
''', '''x := INT_TO_DINT(mobj^.spawnpoint.x) * GVL_DoomC.FRACUNIT;
y := INT_TO_DINT(mobj^.spawnpoint.y) * GVL_DoomC.FRACUNIT;
// somthing is occupying it's position?
IF NOT GVL_Doom.fbMoves.P_CheckPosition(mobj, x, y) THEN
    // no respwan
    RETURN;
END_IF
// spawn a teleport fog at old spot
// because of removal of the body?
mo := P_SpawnMobj(mobj^.x, mobj^.y, mobj^.subsector^.sector^.floorheight, GVL_DoomC.MT_TFOG);
// initiate teleport sound
GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_TELEPT);
// spawn a teleport fog at the new spot
ss := GVL_Doom.fbGeometry.R_PointInSubsector(x, y);
mo := P_SpawnMobj(x, y, ss^.sector^.floorheight, GVL_DoomC.MT_TFOG);
GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_TELEPT);
// spawn the new monster
mthing := ADR(mobj^.spawnpoint);
// spawn it
IF (mobj^.info^.flags AND GVL_DoomC.MF_SPAWNCEILING) <> 0 THEN
    z := 2147483647;
ELSE
    z := -2147483648;
END_IF
// inherit attributes from deceased one
mo := P_SpawnMobj(x, y, z, mobj^.kind);
mo^.spawnpoint := mobj^.spawnpoint;
mo^.angle := GVL_DoomC.ANG45 * DINT_TO_DWORD(INT_TO_DINT(mthing^.angle) / 45);
IF (DINT_TO_DWORD(INT_TO_DINT(mthing^.options)) AND GVL_DoomC.MTF_AMBUSH) <> 0 THEN
    mo^.flags := mo^.flags OR GVL_DoomC.MF_AMBUSH;
END_IF
mo^.reactiontime := 18;
// remove the old monster,
P_RemoveMobj(mobj);
''', None),
("method", "P_MobjThinker", '''METHOD P_MobjThinker
VAR_INPUT
    mobj : POINTER TO mobj_t;
END_VAR
''', '''// momentum movement
IF mobj^.momx <> 0 OR_ELSE mobj^.momy <> 0 OR_ELSE (mobj^.flags AND GVL_DoomC.MF_SKULLFLY) <> 0 THEN
    P_XYMovement(mobj);
    // FIXME: decent NOP/NULL/Nil function pointer please.
    IF mobj^.thinker.func = -1 THEN
        // mobj was removed
        RETURN;
    END_IF
END_IF
IF mobj^.z <> mobj^.floorz OR_ELSE mobj^.momz <> 0 THEN
    P_ZMovement(mobj);
    // FIXME: decent NOP/NULL/Nil function pointer please.
    IF mobj^.thinker.func = -1 THEN
        // mobj was removed
        RETURN;
    END_IF
END_IF
// cycle through states,
// calling action functions at transitions
IF mobj^.tics <> -1 THEN
    mobj^.tics := mobj^.tics - 1;
    // you can cycle through multiple states in a tic
    IF mobj^.tics = 0 THEN
        IF NOT P_SetMobjState(mobj, mobj^.state^.nextstate) THEN
            // freed itself
            RETURN;
        END_IF
    END_IF
ELSE
    // check for nightmare respawn
    IF (mobj^.flags AND GVL_DoomC.MF_COUNTKILL) = 0 THEN
        RETURN;
    END_IF
    IF NOT GVL_Doom.xRespawnmonsters THEN
        RETURN;
    END_IF
    mobj^.movecount := mobj^.movecount + 1;
    IF mobj^.movecount < 12 * GVL_DoomC.TICRATE THEN
        RETURN;
    END_IF
    IF GVL_Doom.leveltime MOD 32 <> 0 THEN
        RETURN;
    END_IF
    IF GVL_Doom.fbDice.P_Random() > 4 THEN
        RETURN;
    END_IF
    P_NightmareRespawn(mobj);
END_IF
''', None),
("method", "P_SpawnMobj", '''METHOD P_SpawnMobj : POINTER TO mobj_t
VAR_INPUT
    x : DINT;
    y : DINT;
    z : DINT;
    kind : DINT;
END_VAR
VAR
    mobj : POINTER TO mobj_t;
    st1 : POINTER TO state_t;
    info : POINTER TO mobjinfo_t;
END_VAR
''', '''GVL_Doom.fbMemory.TakeThinker(TO_DINT(SIZEOF(mobj_t)));
mobj := ADR(GVL_Doom.pTaken^);
info := ADR(GVL_Doom.arMobjinfo[kind]);
mobj^.kind := kind;
mobj^.info := info;
mobj^.x := x;
mobj^.y := y;
mobj^.radius := info^.radius;
mobj^.height := info^.height;
mobj^.flags := info^.flags;
mobj^.health := info^.spawnhealth;
IF GVL_Doom.gameskill <> GVL_DoomC.SK_NIGHTMARE THEN
    mobj^.reactiontime := info^.reactiontime;
END_IF
mobj^.lastlook := GVL_Doom.fbDice.P_Random() MOD GVL_DoomC.MAXPLAYERS;
// do not set the state with P_SetMobjState,
// because action routines can not be called yet
st1 := ADR(GVL_Doom.arStates[info^.spawnstate]);
mobj^.state := st1;
mobj^.tics := st1^.tics;
mobj^.sprite := st1^.sprite;
mobj^.frame := st1^.frame;
// set subsector and/or block links
GVL_Doom.fbGeometry.P_SetThingPosition(mobj);
mobj^.floorz := mobj^.subsector^.sector^.floorheight;
mobj^.ceilingz := mobj^.subsector^.sector^.ceilingheight;
IF z = -2147483648 THEN
    mobj^.z := mobj^.floorz;
ELSIF z = 2147483647 THEN
    mobj^.z := mobj^.ceilingz - mobj^.info^.height;
ELSE
    mobj^.z := z;
END_IF
mobj^.thinker.func := GVL_DoomC.F_P_MOBJ_THINKER;
GVL_Doom.fbThinkers.P_AddThinker(ADR(mobj^.thinker));
P_SpawnMobj := mobj;
''', "POINTER"),
("method", "P_RemoveMobj", '''METHOD P_RemoveMobj
VAR_INPUT
    mobj : POINTER TO mobj_t;
END_VAR
''', '''IF (mobj^.flags AND GVL_DoomC.MF_SPECIAL) <> 0 AND_THEN (mobj^.flags AND GVL_DoomC.MF_DROPPED) = 0 AND_THEN mobj^.kind <> GVL_DoomC.MT_INV AND_THEN mobj^.kind <> GVL_DoomC.MT_INS THEN
    GVL_Doom.arItemrespawnque[GVL_Doom.iquehead] := mobj^.spawnpoint;
    GVL_Doom.arItemrespawntime[GVL_Doom.iquehead] := GVL_Doom.leveltime;
    GVL_Doom.iquehead := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.iquehead + 1) AND 16#7F);
    // lose one off the end?
    IF GVL_Doom.iquehead = GVL_Doom.iquetail THEN
        GVL_Doom.iquetail := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.iquetail + 1) AND 16#7F);
    END_IF
END_IF
// unlink from sector and block lists
GVL_Doom.fbGeometry.P_UnsetThingPosition(mobj);
// stop any playing sound
GVL_Doom.fbSounds.S_StopSound(ADR(mobj^));
// free block
GVL_Doom.fbThinkers.P_RemoveThinker(ADR(mobj^));
''', None),
("method", "P_RespawnSpecials", '''METHOD P_RespawnSpecials
VAR
    x : DINT;
    y : DINT;
    z : DINT;
    ss : POINTER TO subsector_t;
    mo : POINTER TO mobj_t;
    mthing : POINTER TO mapthing_t;
    i : DINT;
END_VAR
''', '''// only respawn items in deathmatch
IF GVL_Doom.deathmatch <> 2 THEN
    RETURN;
END_IF
// nothing left to respawn?
IF GVL_Doom.iquehead = GVL_Doom.iquetail THEN
    RETURN;
END_IF
// wait at least 30 seconds
IF GVL_Doom.leveltime - GVL_Doom.arItemrespawntime[GVL_Doom.iquetail] < 30 * GVL_DoomC.TICRATE THEN
    RETURN;
END_IF
mthing := ADR(GVL_Doom.arItemrespawnque[GVL_Doom.iquetail]);
x := INT_TO_DINT(mthing^.x) * GVL_DoomC.FRACUNIT;
y := INT_TO_DINT(mthing^.y) * GVL_DoomC.FRACUNIT;
// spawn a teleport fog at the new spot
ss := GVL_Doom.fbGeometry.R_PointInSubsector(x, y);
mo := P_SpawnMobj(x, y, ss^.sector^.floorheight, GVL_DoomC.MT_IFOG);
GVL_Doom.fbSounds.S_StartSound(ADR(mo^), GVL_DoomC.SFX_ITMBK);
// find which type to spawn
FOR i := 0 TO GVL_DoomC.NUMMOBJTYPES - 1 DO
    IF INT_TO_DINT(mthing^.kind) = GVL_Doom.arMobjinfo[i].doomednum THEN
        EXIT;
    END_IF
END_FOR
// spawn it
IF (GVL_Doom.arMobjinfo[i].flags AND GVL_DoomC.MF_SPAWNCEILING) <> 0 THEN
    z := 2147483647;
ELSE
    z := -2147483648;
END_IF
mo := P_SpawnMobj(x, y, z, i);
mo^.spawnpoint := mthing^;
mo^.angle := GVL_DoomC.ANG45 * DINT_TO_DWORD(INT_TO_DINT(mthing^.angle) / 45);
// pull it from the que
GVL_Doom.iquetail := DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.iquetail + 1) AND 16#7F);
''', None),
("method", "P_SpawnPlayer", '''// Called when a player is spawned on the level.
// Most of the player structure stays unchanged
// between levels.
METHOD P_SpawnPlayer
VAR_INPUT
    mthing : POINTER TO mapthing_t;
END_VAR
VAR
    p : POINTER TO player_t;
    x : DINT;
    y : DINT;
    z : DINT;
    mobj : POINTER TO mobj_t;
    i : DINT;
END_VAR
''', '''IF INT_TO_DINT(mthing^.kind) = 0 THEN
    RETURN;
END_IF
// not playing?
IF NOT GVL_Doom.arxPlayeringame[INT_TO_DINT(mthing^.kind) - 1] THEN
    RETURN;
END_IF
p := ADR(GVL_Doom.arPlayers[INT_TO_DINT(mthing^.kind) - 1]);
IF p^.playerstate = GVL_DoomC.PST_REBORN THEN
    GVL_Doom.fbGame.G_PlayerReborn(INT_TO_DINT(mthing^.kind) - 1);
END_IF
x := INT_TO_DINT(mthing^.x) * GVL_DoomC.FRACUNIT;
y := INT_TO_DINT(mthing^.y) * GVL_DoomC.FRACUNIT;
z := -2147483648;
mobj := P_SpawnMobj(x, y, z, GVL_DoomC.MT_PLAYER);
// set color translations for player sprites
IF INT_TO_DINT(mthing^.kind) > 1 THEN
    mobj^.flags := mobj^.flags OR DINT_TO_DWORD((INT_TO_DINT(mthing^.kind) - 1) * 67108864);
END_IF
mobj^.angle := GVL_DoomC.ANG45 * DINT_TO_DWORD(INT_TO_DINT(mthing^.angle) / 45);
mobj^.player := p;
mobj^.health := p^.health;
p^.mo := mobj;
p^.playerstate := GVL_DoomC.PST_LIVE;
p^.refire := 0;
p^.message := '';
p^.damagecount := 0;
p^.bonuscount := 0;
p^.extralight := 0;
p^.fixedcolormap := 0;
p^.viewheight := GVL_DoomC.VIEWHEIGHT;
// setup gun psprite
GVL_Doom.fbWeapons.P_SetupPsprites(p);
// give all cards in death match mode
IF GVL_Doom.deathmatch <> 0 THEN
    FOR i := 0 TO GVL_DoomC.NUMCARDS - 1 DO
        p^.arxCards[i] := TRUE;
    END_FOR
END_IF
IF INT_TO_DINT(mthing^.kind) - 1 = GVL_Doom.consoleplayer THEN
    // wake up the status bar
    GVL_Doom.fbGame.ST_StartPlayer();
END_IF
''', None),
("method", "P_SpawnMapThing", '''// The fields of the mapthing should
// already be in host byte order.
METHOD P_SpawnMapThing
VAR_INPUT
    mthing : POINTER TO mapthing_t;
END_VAR
VAR
    i : DINT;
    bit1 : DINT;
    mobj : POINTER TO mobj_t;
    x : DINT;
    y : DINT;
    z : DINT;
END_VAR
''', '''// count deathmatch start positions
IF INT_TO_DINT(mthing^.kind) = 11 THEN
    IF GVL_Doom.numdeathmatchstarts < 10 THEN
        GVL_Doom.arDeathmatchstarts[GVL_Doom.numdeathmatchstarts] := mthing^;
        GVL_Doom.numdeathmatchstarts := GVL_Doom.numdeathmatchstarts + 1;
    END_IF
    RETURN;
END_IF
IF INT_TO_DINT(mthing^.kind) <= 0 THEN
    // For some reason, Vanilla Doom accepts/ignores this.
    RETURN;
END_IF
// check for players specially
IF INT_TO_DINT(mthing^.kind) <= 4 THEN
    // save spots for respawning in network games
    GVL_Doom.arPlayerstarts[INT_TO_DINT(mthing^.kind) - 1] := mthing^;
    IF GVL_Doom.deathmatch = 0 THEN
        P_SpawnPlayer(mthing);
    END_IF
    RETURN;
END_IF
// check for apropriate skill level
IF NOT GVL_Doom.xNetgame AND_THEN DWORD_TO_DINT(DINT_TO_DWORD(INT_TO_DINT(mthing^.options)) AND 16#10) <> 0 THEN
    RETURN;
END_IF
IF GVL_Doom.gameskill = GVL_DoomC.SK_BABY THEN
    bit1 := 1;
ELSIF GVL_Doom.gameskill = GVL_DoomC.SK_NIGHTMARE THEN
    bit1 := 4;
ELSE
    bit1 := DWORD_TO_DINT(SHL(DWORD#1, GVL_Doom.gameskill - 1));
END_IF
IF DWORD_TO_DINT(DINT_TO_DWORD(INT_TO_DINT(mthing^.options)) AND DINT_TO_DWORD(bit1)) = 0 THEN
    RETURN;
END_IF
// find which type to spawn
FOR i := 0 TO GVL_DoomC.NUMMOBJTYPES - 1 DO
    IF INT_TO_DINT(mthing^.kind) = GVL_Doom.arMobjinfo[i].doomednum THEN
        EXIT;
    END_IF
END_FOR
IF i = GVL_DoomC.NUMMOBJTYPES THEN
    GVL_Doom.sError := 'P_SpawnMapThing: Unknown type';
    RETURN;
END_IF
// don't spawn keycards and players in deathmatch
IF GVL_Doom.deathmatch <> 0 AND_THEN (GVL_Doom.arMobjinfo[i].flags AND GVL_DoomC.MF_NOTDMATCH) <> 0 THEN
    RETURN;
END_IF
// don't spawn any monsters if -nomonsters
IF GVL_Doom.xNomonsters AND_THEN (i = GVL_DoomC.MT_SKULL OR_ELSE (GVL_Doom.arMobjinfo[i].flags AND GVL_DoomC.MF_COUNTKILL) <> 0) THEN
    RETURN;
END_IF
// spawn it
x := INT_TO_DINT(mthing^.x) * GVL_DoomC.FRACUNIT;
y := INT_TO_DINT(mthing^.y) * GVL_DoomC.FRACUNIT;
IF (GVL_Doom.arMobjinfo[i].flags AND GVL_DoomC.MF_SPAWNCEILING) <> 0 THEN
    z := 2147483647;
ELSE
    z := -2147483648;
END_IF
mobj := P_SpawnMobj(x, y, z, i);
mobj^.spawnpoint := mthing^;
IF mobj^.tics > 0 THEN
    mobj^.tics := 1 + GVL_Doom.fbDice.P_Random() MOD mobj^.tics;
END_IF
IF (mobj^.flags AND GVL_DoomC.MF_COUNTKILL) <> 0 THEN
    GVL_Doom.totalkills := GVL_Doom.totalkills + 1;
END_IF
IF (mobj^.flags AND GVL_DoomC.MF_COUNTITEM) <> 0 THEN
    GVL_Doom.totalitems := GVL_Doom.totalitems + 1;
END_IF
mobj^.angle := GVL_DoomC.ANG45 * DINT_TO_DWORD(INT_TO_DINT(mthing^.angle) / 45);
IF (DINT_TO_DWORD(INT_TO_DINT(mthing^.options)) AND GVL_DoomC.MTF_AMBUSH) <> 0 THEN
    mobj^.flags := mobj^.flags OR GVL_DoomC.MF_AMBUSH;
END_IF
''', None),
("method", "P_SpawnPuff", '''METHOD P_SpawnPuff
VAR_INPUT
    x : DINT;
    y : DINT;
    z : DINT;
END_VAR
VAR
    th : POINTER TO mobj_t;
END_VAR
''', '''z := z + GVL_Doom.fbDice.P_SubRandom() * 1024;
th := P_SpawnMobj(x, y, z, GVL_DoomC.MT_PUFF);
th^.momz := GVL_DoomC.FRACUNIT;
th^.tics := th^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3);
IF th^.tics < 1 THEN
    th^.tics := 1;
END_IF
// don't make punches spark on the wall
IF GVL_Doom.attackrange = GVL_DoomC.MELEERANGE THEN
    P_SetMobjState(th, GVL_DoomC.S_PUFF3);
END_IF
''', None),
("method", "P_SpawnBlood", '''METHOD P_SpawnBlood
VAR_INPUT
    x : DINT;
    y : DINT;
    z : DINT;
    damage : DINT;
END_VAR
VAR
    th : POINTER TO mobj_t;
END_VAR
''', '''z := z + GVL_Doom.fbDice.P_SubRandom() * 1024;
th := P_SpawnMobj(x, y, z, GVL_DoomC.MT_BLOOD);
th^.momz := GVL_DoomC.FRACUNIT * 2;
th^.tics := th^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3);
IF th^.tics < 1 THEN
    th^.tics := 1;
END_IF
IF damage <= 12 AND_THEN damage >= 9 THEN
    P_SetMobjState(th, GVL_DoomC.S_BLOOD2);
ELSIF damage < 9 THEN
    P_SetMobjState(th, GVL_DoomC.S_BLOOD3);
END_IF
''', None),
("method", "P_CheckMissileSpawn", '''// Moves the missile forward a bit
// and possibly explodes it right there.
METHOD P_CheckMissileSpawn
VAR_INPUT
    th : POINTER TO mobj_t;
END_VAR
''', '''th^.tics := th^.tics - DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 3);
IF th^.tics < 1 THEN
    th^.tics := 1;
END_IF
// move a little forward so an angle can
// be computed if it immediately explodes
th^.x := th^.x + DoomShr(th^.momx, 1);
th^.y := th^.y + DoomShr(th^.momy, 1);
th^.z := th^.z + DoomShr(th^.momz, 1);
IF NOT GVL_Doom.fbMoves.P_TryMove(th, th^.x, th^.y) THEN
    P_ExplodeMissile(th);
END_IF
''', None),
("method", "P_SpawnMissile", '''METHOD P_SpawnMissile : POINTER TO mobj_t
VAR_INPUT
    source : POINTER TO mobj_t;
    dest : POINTER TO mobj_t;
    kind : DINT;
END_VAR
VAR
    th : POINTER TO mobj_t;
    an : DWORD;
    dist : DINT;
END_VAR
''', '''th := P_SpawnMobj(source^.x, source^.y, source^.z + 32 * GVL_DoomC.FRACUNIT, kind);
IF th^.info^.seesound <> 0 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(th^), th^.info^.seesound);
END_IF
// where it came from
th^.target := source;
an := GVL_Doom.fbGeometry.R_PointToAngle2(source^.x, source^.y, dest^.x, dest^.y);
// fuzzy player
IF (dest^.flags AND GVL_DoomC.MF_SHADOW) <> 0 THEN
    an := an + DINT_TO_DWORD(GVL_Doom.fbDice.P_SubRandom() * 1048576);
END_IF
th^.angle := an;
an := SHR(an, GVL_DoomC.ANGLETOFINESHIFT);
th^.momx := DoomMul(th^.info^.speed, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(an)]);
th^.momy := DoomMul(th^.info^.speed, GVL_Doom.arFinesine[DWORD_TO_DINT(an)]);
dist := GVL_Doom.fbGeometry.P_AproxDistance(dest^.x - source^.x, dest^.y - source^.y);
dist := dist / th^.info^.speed;
IF dist < 1 THEN
    dist := 1;
END_IF
th^.momz := (dest^.z - source^.z) / dist;
P_CheckMissileSpawn(th);
P_SpawnMissile := th;
''', "POINTER"),
("method", "P_SpawnPlayerMissile", '''// Tries to aim at a nearby monster
METHOD P_SpawnPlayerMissile
VAR_INPUT
    source : POINTER TO mobj_t;
    kind : DINT;
END_VAR
VAR
    th : POINTER TO mobj_t;
    an : DWORD;
    x : DINT;
    y : DINT;
    z : DINT;
    slope : DINT;
END_VAR
''', '''// see which target is to be aimed at
an := source^.angle;
slope := GVL_Doom.fbMoves.P_AimLineAttack(source, an, 1024 * GVL_DoomC.FRACUNIT);
IF GVL_Doom.linetarget = 0 THEN
    an := an + 16#4000000;
    slope := GVL_Doom.fbMoves.P_AimLineAttack(source, an, 1024 * GVL_DoomC.FRACUNIT);
    IF GVL_Doom.linetarget = 0 THEN
        an := an - 16#8000000;
        slope := GVL_Doom.fbMoves.P_AimLineAttack(source, an, 1024 * GVL_DoomC.FRACUNIT);
    END_IF
    IF GVL_Doom.linetarget = 0 THEN
        an := source^.angle;
        slope := 0;
    END_IF
END_IF
x := source^.x;
y := source^.y;
z := source^.z + 32 * GVL_DoomC.FRACUNIT;
th := P_SpawnMobj(x, y, z, kind);
IF th^.info^.seesound <> 0 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(th^), th^.info^.seesound);
END_IF
th^.target := source;
th^.angle := an;
th^.momx := DoomMul(th^.info^.speed, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(SHR(an, GVL_DoomC.ANGLETOFINESHIFT))]);
th^.momy := DoomMul(th^.info^.speed, GVL_Doom.arFinesine[DWORD_TO_DINT(SHR(an, GVL_DoomC.ANGLETOFINESHIFT))]);
th^.momz := DoomMul(th^.info^.speed, slope);
P_CheckMissileSpawn(th);
''', None),
("method", "P_SubstNullMobj", '''// DOOM looked at things that are not there without a crash. Give it
// a thing that does nothing instead
METHOD P_SubstNullMobj : POINTER TO mobj_t
VAR_INPUT
    mobj : POINTER TO mobj_t;
END_VAR
''', '''IF mobj = 0 THEN
    P_SubstNullMobj := ADR(GVL_Doom.dummy_mobj);
    RETURN;
END_IF
P_SubstNullMobj := mobj;
''', "POINTER"),
("fb", "FB_DoomSounds", '''// Which sounds play, how loud, and left or right. The browser plays them.
// And which song plays. FB_DoomSong plays it.
// Translated from id Software's s_sound.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomSounds
VAR_OUTPUT
    xReady : BOOL;
    arnLump : ARRAY[0..108] OF DINT; // where every sound is in the WAD, -1 = not there
    arVoices : ARRAY[0..7] OF ST_DoomVoice; // for the page
    arnSong : ARRAY[0..67] OF DINT; // where every song is in the WAD, -1 = not there
    nSong : DINT; // the song that plays, 0 = none, below 0 = play it only once
    xSongPaused : BOOL;
END_VAR
VAR
    arliLength : ARRAY[0..108] OF LINT; // how long every sound is, in nanoseconds
    arChannels : ARRAY[0..7] OF channel_t;
    nVolume : DINT; // results of S_AdjustSoundParams
    nSep : DINT;
    xMus_paused : BOOL; // the game thinks that the music is paused
END_VAR
VAR CONSTANT
    NUMSFX : DINT := 109;
    NUMMUSIC : DINT := 68;
    SND_CHANNELS : DINT := 8;
    // when to clip out sounds
    S_CLIPPING_DIST : DINT := 78643200; // 1200 units
    // distance to origin when sounds should be maxed out
    S_CLOSE_DIST : DINT := 13107200; // 200 units
    // the range of distances in which the volume goes down
    S_ATTENUATOR : DINT := 1000;
    S_STEREO_SWING : DINT := 6291456; // 96 units
    NORM_SEP : DINT := 128; // the middle: 0 = left, 255 = right
END_VAR
''', '''''', None),
("method", "Prepare", '''// ---- once, when the WAD is there: find all sounds and songs
METHOD Prepare
VAR
    i : DINT;
    nLump : DINT;
    nSize : DINT;
    nCount : DINT;
    nRate : DINT;
    pLump : POINTER TO BYTE;
END_VAR
''', '''FOR i := 0 TO NUMSFX - 1 DO
    arnLump[i] := -1;
    nLump := -1;
    IF i > 0 THEN
        nLump := GVL_Doom.fbFiles.W_CheckNumForName(GVL_DoomText.arsSound[i]);
    END_IF
    IF nLump >= 0 THEN
        // A sound: type (3), samples per second, number of samples, then the samples.
        // The first and the last 16 are only padding
        nSize := GVL_Doom.fbFiles.W_LumpLength(nLump);
        pLump := GVL_Doom.fbFiles.W_LumpData(nLump);
        IF (nSize > 56) AND (nSize < 4194304) THEN
            nRate := BYTE_TO_DINT(pLump[2]) + BYTE_TO_DINT(pLump[3]) * 256;
            nCount := BYTE_TO_DINT(pLump[4]) + BYTE_TO_DINT(pLump[5]) * 256 + BYTE_TO_DINT(pLump[6]) * 65536;
            IF (pLump[0] = 3) AND (pLump[1] = 0) AND (pLump[7] = 0) AND (nRate >= 8000) AND (nCount > 48) AND (nCount <= nSize - 8) THEN
                arnLump[i] := nLump;
                arliLength[i] := DINT_TO_LINT(nCount - 32) * 1000000000 / nRate;
            END_IF
        END_IF
    END_IF
END_FOR
arnSong[0] := -1;
FOR i := 1 TO NUMMUSIC - 1 DO
    arnSong[i] := GVL_Doom.fbFiles.W_CheckNumForName(GVL_DoomText.arsMusic[i]);
END_FOR
xReady := TRUE;
''', None),
("method", "S_StopChannel", '''METHOD PRIVATE S_StopChannel
VAR_INPUT
    cnum : DINT;
END_VAR
''', '''IF arChannels[cnum].sfx <> 0 THEN
    // stop the sound playing. One that is over needs no stop
    IF LTIME_TO_LINT(LTIME()) < arChannels[cnum].liEnd THEN
        arChannels[cnum].nNo := (arChannels[cnum].nNo + 1) MOD 256;
        arVoices[cnum].bySound := 0;
        arVoices[cnum].byNo := DINT_TO_BYTE(arChannels[cnum].nNo);
    END_IF
    arChannels[cnum].sfx := 0;
END_IF
''', None),
("method", "S_Start", '''// ---- Per level startup code.
// Kills playing sounds at start of level,
// determines music if any, changes music.
METHOD S_Start
VAR
    cnum : DINT;
    mnum : DINT;
END_VAR
VAR CONSTANT
    // the levels of episode 4 borrow their songs: e3m4, e3m2, e3m3, e1m5, e2m7, e2m4, e2m6, e2m5, e1m9
    arnSpmus : ARRAY[0..8] OF DINT := [22, 20, 21, 5, 16, 13, 15, 14, 9];
END_VAR
''', '''// kill all playing sounds at start of level
//  (trust me - a good idea)
FOR cnum := 0 TO SND_CHANNELS - 1 DO
    S_StopChannel(cnum);
END_FOR
// start new music for the level
xMus_paused := FALSE;
IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
    mnum := GVL_DoomC.MUS_RUNNIN + GVL_Doom.gamemap - 1;
ELSIF GVL_Doom.gameepisode < 4 THEN
    mnum := GVL_DoomC.MUS_E1M1 + (GVL_Doom.gameepisode - 1) * 9 + GVL_Doom.gamemap - 1;
ELSE
    mnum := arnSpmus[LIMIT(0, GVL_Doom.gamemap - 1, 8)];
END_IF
S_ChangeMusic(mnum, TRUE);
''', None),
("method", "S_StartMusic", '''// Starts some music with the music id found in sounds.h. It plays only once
METHOD S_StartMusic
VAR_INPUT
    m_id : DINT;
END_VAR
''', '''S_ChangeMusic(m_id, FALSE);
''', None),
("method", "S_ChangeMusic", '''METHOD S_ChangeMusic
VAR_INPUT
    musicnum : DINT;
    xLooping : BOOL;
END_VAR
''', '''IF (musicnum < 1) OR (musicnum >= NUMMUSIC) THEN
    RETURN;
END_IF
IF arnSong[musicnum] < 0 THEN
    RETURN; // not in this WAD. The original stopped the game here
END_IF
IF ABS(nSong) = musicnum THEN
    RETURN;
END_IF
IF xLooping THEN
    nSong := musicnum;
ELSE
    nSong := -musicnum;
END_IF
xSongPaused := FALSE;
''', None),
("method", "S_PauseSound", '''// Stop and resume music, during game PAUSE.
METHOD S_PauseSound
''', '''IF nSong <> 0 AND_THEN NOT xMus_paused THEN
    xSongPaused := TRUE;
    xMus_paused := TRUE;
END_IF
''', None),
("method", "S_ResumeSound", '''METHOD S_ResumeSound
''', '''IF nSong <> 0 AND_THEN xMus_paused THEN
    xSongPaused := FALSE;
    xMus_paused := FALSE;
END_IF
''', None),
("method", "S_StopSound", '''METHOD S_StopSound
VAR_INPUT
    origin : POINTER TO degenmobj_t;
END_VAR
VAR
    cnum : DINT;
END_VAR
''', '''FOR cnum := 0 TO SND_CHANNELS - 1 DO
    IF arChannels[cnum].sfx <> 0 AND_THEN arChannels[cnum].origin = origin THEN
        S_StopChannel(cnum);
        EXIT;
    END_IF
END_FOR
''', None),
("method", "S_GetChannel", '''// ---- If none available, return -1.  Otherwise channel #.
METHOD PRIVATE S_GetChannel : DINT
VAR_INPUT
    origin : POINTER TO degenmobj_t;
    sfx : DINT;
END_VAR
VAR
    cnum : DINT;
END_VAR
''', '''S_GetChannel := -1;
// Find an open channel
FOR cnum := 0 TO SND_CHANNELS - 1 DO
    IF arChannels[cnum].sfx = 0 THEN
        S_GetChannel := cnum;
        EXIT;
    ELSIF origin <> 0 AND_THEN arChannels[cnum].origin = origin THEN
        S_StopChannel(cnum);
        S_GetChannel := cnum;
        EXIT;
    END_IF
END_FOR
// None available
IF S_GetChannel < 0 THEN
    // Look for lower priority
    FOR cnum := 0 TO SND_CHANNELS - 1 DO
        IF GVL_DoomTables.arnSoundPriority[arChannels[cnum].sfx] >= GVL_DoomTables.arnSoundPriority[sfx] THEN
            // kick out lower priority.
            S_StopChannel(cnum);
            S_GetChannel := cnum;
            EXIT;
        END_IF
    END_FOR
END_IF
''', "DINT"),
("method", "S_AdjustSoundParams", '''// ---- Changes volume and stereo-separation variables
//  from the norm of a sound effect to be played.
// If the sound is not audible, returns FALSE.
// Otherwise, modifies parameters and returns TRUE.
METHOD PRIVATE S_AdjustSoundParams : BOOL
VAR_INPUT
    listener : POINTER TO mobj_t;
    source : POINTER TO degenmobj_t;
END_VAR
VAR
    approx_dist : DINT;
    adx : DINT;
    ady : DINT;
    angle : DWORD;
END_VAR
''', '''// calculate the distance to sound origin
//  and clip it if necessary
adx := ABS(listener^.x - source^.x);
ady := ABS(listener^.y - source^.y);
// From _GG1_ p.428. Appox. eucledian distance fast.
approx_dist := adx + ady - MIN(adx, ady) / 2;
IF GVL_Doom.gamemap <> 8 AND_THEN approx_dist > S_CLIPPING_DIST THEN
    S_AdjustSoundParams := FALSE;
    RETURN;
END_IF
// angle of source to listener
angle := GVL_Doom.fbGeometry.R_PointToAngle2(listener^.x, listener^.y, source^.x, source^.y);
IF angle > listener^.angle THEN
    angle := angle - listener^.angle;
ELSE
    angle := angle + (16#FFFFFFFF - listener^.angle);
END_IF
angle := SHR(angle, GVL_DoomC.ANGLETOFINESHIFT);
// stereo separation
nSep := 128 - DoomShr(DoomMul(S_STEREO_SWING, GVL_Doom.arFinesine[DWORD_TO_DINT(angle)]), GVL_DoomC.FRACBITS);
// volume calculation
nVolume := GVL_Doom.stLink.nSfxVolume * 8;
IF approx_dist >= S_CLOSE_DIST THEN
    IF GVL_Doom.gamemap = 8 THEN
        approx_dist := MIN(approx_dist, S_CLIPPING_DIST);
        nVolume := 15 + (nVolume - 15) * DoomShr(S_CLIPPING_DIST - approx_dist, GVL_DoomC.FRACBITS) / S_ATTENUATOR;
    ELSE
        // distance effect
        nVolume := nVolume * DoomShr(S_CLIPPING_DIST - approx_dist, GVL_DoomC.FRACBITS) / S_ATTENUATOR;
    END_IF
END_IF
S_AdjustSoundParams := nVolume > 0;
''', "BOOL"),
("method", "SetVoice", '''// ---- nVolume and nSep become a volume for each speaker, 0 to 255
METHOD PRIVATE SetVoice
VAR_INPUT
    cnum : DINT;
END_VAR
''', '''arVoices[cnum].byLeft := DINT_TO_BYTE(LIMIT(0, (254 - nSep) * nVolume / 127, 255));
arVoices[cnum].byRight := DINT_TO_BYTE(LIMIT(0, nSep * nVolume / 127, 255));
''', None),
("method", "S_StartSound", '''METHOD S_StartSound
VAR_INPUT
    origin : POINTER TO degenmobj_t; // 0 = the player or the menu
    sfx_id : DINT;
END_VAR
VAR
    cnum : DINT;
    listener : POINTER TO mobj_t;
    pListener : POINTER TO degenmobj_t;
    xAudible : BOOL;
END_VAR
''', '''// check for bogus sound #
IF NOT xReady OR_ELSE sfx_id < 1 OR_ELSE sfx_id >= NUMSFX THEN
    RETURN;
END_IF
// Initialize sound parameters
nVolume := GVL_Doom.stLink.nSfxVolume * 8;
nSep := NORM_SEP;
listener := GVL_Doom.arPlayers[GVL_Doom.consoleplayer].mo;
IF origin <> 0 AND_THEN listener <> 0 THEN
    // Check to see if it is audible,
    //  and if not, modify the params
    pListener := ADR(listener^);
    IF origin <> pListener THEN
        xAudible := S_AdjustSoundParams(listener, origin);
        IF origin^.x = listener^.x AND_THEN origin^.y = listener^.y THEN
            nSep := NORM_SEP;
        END_IF
        IF NOT xAudible THEN
            RETURN;
        END_IF
    END_IF
END_IF
// kill old sound
S_StopSound(origin);
// try to find a channel
cnum := S_GetChannel(origin, sfx_id);
IF cnum < 0 THEN
    RETURN;
END_IF
arChannels[cnum].sfx := sfx_id;
arChannels[cnum].origin := origin;
arChannels[cnum].liEnd := LTIME_TO_LINT(LTIME()) + arliLength[sfx_id];
arChannels[cnum].nNo := (arChannels[cnum].nNo + 1) MOD 256;
arVoices[cnum].bySound := DINT_TO_BYTE(sfx_id);
arVoices[cnum].byNo := DINT_TO_BYTE(arChannels[cnum].nNo);
SetVoice(cnum);
''', None),
("method", "S_UpdateSounds", '''// ---- after every step of the game: sounds and player move
METHOD S_UpdateSounds
VAR_INPUT
    listener : POINTER TO mobj_t;
END_VAR
VAR
    cnum : DINT;
    pListener : POINTER TO degenmobj_t;
END_VAR
''', '''IF listener <> 0 THEN
    pListener := ADR(listener^);
END_IF
FOR cnum := 0 TO SND_CHANNELS - 1 DO
    IF arChannels[cnum].sfx <> 0 THEN
        IF LTIME_TO_LINT(LTIME()) >= arChannels[cnum].liEnd THEN
            // if channel is allocated but sound has stopped,
            //  free it
            S_StopChannel(cnum);
        ELSIF arChannels[cnum].origin <> 0 AND_THEN listener <> 0 AND_THEN arChannels[cnum].origin <> pListener THEN
            // check non-local sounds for distance clipping
            //  or modify their params
            IF S_AdjustSoundParams(listener, arChannels[cnum].origin) THEN
                SetVoice(cnum);
            ELSE
                S_StopChannel(cnum);
            END_IF
        END_IF
    END_IF
END_FOR
''', None),
("fb", "FB_DoomThinkers", '''// Everything that moves by itself, once per step.
// Translated from id Software's p_tick.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomThinkers
''', '''
''', None),
("method", "P_InitThinkers", '''METHOD P_InitThinkers
''', '''GVL_Doom.thinkercap.next := ADR(GVL_Doom.thinkercap);
GVL_Doom.thinkercap.prev := GVL_Doom.thinkercap.next;
''', None),
("method", "P_AddThinker", '''// Adds a new thinker at the end of the list.
METHOD P_AddThinker
VAR_INPUT
    thinker : POINTER TO thinker_t;
END_VAR
''', '''GVL_Doom.thinkercap.prev^.next := thinker;
thinker^.next := ADR(GVL_Doom.thinkercap);
thinker^.prev := GVL_Doom.thinkercap.prev;
GVL_Doom.thinkercap.prev := thinker;
''', None),
("method", "P_RunThinkers", '''METHOD P_RunThinkers
VAR
    currentthinker : POINTER TO thinker_t;
END_VAR
''', '''currentthinker := GVL_Doom.thinkercap.next;
WHILE currentthinker <> ADR(GVL_Doom.thinkercap) DO
    IF currentthinker^.func = -1 THEN
        // time to remove it
        currentthinker^.next^.prev := currentthinker^.prev;
        currentthinker^.prev^.next := currentthinker^.next;
        GVL_Doom.fbMemory.Z_FreeThinker(currentthinker);
    ELSE
        IF currentthinker^.func <> 0 THEN
            GVL_Doom.fbActions.Think(currentthinker^.func, currentthinker);
        END_IF
    END_IF
    currentthinker := currentthinker^.next;
END_WHILE
''', None),
("method", "P_Ticker", '''METHOD P_Ticker
VAR
    i : DINT;
END_VAR
''', '''// run the tic
IF GVL_Doom.xPaused THEN
    RETURN;
END_IF
// pause if in menu and at least one tic has been run
IF NOT GVL_Doom.xNetgame AND_THEN GVL_Doom.stLink.nMenuActive <> 0 AND_THEN NOT GVL_Doom.xDemoplayback AND_THEN GVL_Doom.arPlayers[GVL_Doom.consoleplayer].viewz <> 1 THEN
    RETURN;
END_IF
FOR i := 0 TO GVL_DoomC.MAXPLAYERS - 1 DO
    IF GVL_Doom.arxPlayeringame[i] THEN
        GVL_Doom.fbWalk.P_PlayerThink(ADR(GVL_Doom.arPlayers[i]));
    END_IF
END_FOR
P_RunThinkers();
GVL_Doom.fbSpecials.P_UpdateSpecials();
GVL_Doom.fbThings.P_RespawnSpecials();
// for par times
GVL_Doom.leveltime := GVL_Doom.leveltime + 1;
''', None),
("method", "P_RemoveThinker", '''// The function of a thinker that must go. The thinker itself is
// removed from the list by P_RunThinkers
METHOD P_RemoveThinker
VAR_INPUT
    thinker : POINTER TO thinker_t;
END_VAR
''', '''thinker^.func := -1;
''', None),
("fb", "FB_DoomTitle", '''// The title and the demos.
// Translated from id Software's d_main.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomTitle
''', '''
''', None),
("method", "D_PageTicker", '''// Handles timing for warped projection
METHOD D_PageTicker
''', '''GVL_Doom.pagetic := GVL_Doom.pagetic - 1;
IF GVL_Doom.pagetic < 0 THEN
    D_AdvanceDemo();
END_IF
''', None),
("method", "D_AdvanceDemo", '''// Called after each demo or intro demosequence finishes
METHOD D_AdvanceDemo
''', '''GVL_Doom.xAdvancedemo := TRUE;
''', None),
("method", "D_DoAdvanceDemo", '''// This cycles through the demo sequences.
// FIXME - version dependend demo numbers?
METHOD D_DoAdvanceDemo
''', '''// not reborn
GVL_Doom.arPlayers[GVL_Doom.consoleplayer].playerstate := GVL_DoomC.PST_LIVE;
GVL_Doom.xAdvancedemo := FALSE;
// no save / end game here
GVL_Doom.xUsergame := FALSE;
GVL_Doom.xPaused := FALSE;
GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
// The Ultimate Doom executable changed the demo sequence to add
// a DEMO4 demo.  Final Doom was based on Ultimate, so also
// includes this change; however, the Final Doom IWADs do not
// include a DEMO4 lump, so the game bombs out with an error
// when it reaches this point in the demo sequence.
// However! There is an alternate version of Final Doom that
// includes a fixed executable.
IF GVL_Doom.gameversion = GVL_DoomC.EXE_ULTIMATE OR_ELSE GVL_Doom.gameversion = GVL_DoomC.EXE_FINAL THEN
    GVL_Doom.demosequence := (GVL_Doom.demosequence + 1) MOD 7;
ELSE
    GVL_Doom.demosequence := (GVL_Doom.demosequence + 1) MOD 6;
END_IF
CASE GVL_Doom.demosequence OF
    0:
        IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
            GVL_Doom.pagetic := GVL_DoomC.TICRATE * 11;
        ELSE
            GVL_Doom.pagetic := 170;
        END_IF
        GVL_Doom.gamestate := GVL_DoomC.GS_DEMOSCREEN;
        GVL_Doom.pagename := 'TITLEPIC';
        IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
            GVL_Doom.fbSounds.S_StartMusic(GVL_DoomC.MUS_DM2TTL);
        ELSE
            GVL_Doom.fbSounds.S_StartMusic(GVL_DoomC.MUS_INTRO);
        END_IF
    1:
        GVL_Doom.fbGame.G_DeferedPlayDemo('demo1');
    2:
        GVL_Doom.pagetic := 200;
        GVL_Doom.gamestate := GVL_DoomC.GS_DEMOSCREEN;
        GVL_Doom.pagename := 'CREDIT';
    3:
        GVL_Doom.fbGame.G_DeferedPlayDemo('demo2');
    4:
        GVL_Doom.gamestate := GVL_DoomC.GS_DEMOSCREEN;
        IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
            GVL_Doom.pagetic := GVL_DoomC.TICRATE * 11;
            GVL_Doom.pagename := 'TITLEPIC';
            GVL_Doom.fbSounds.S_StartMusic(GVL_DoomC.MUS_DM2TTL);
        ELSE
            GVL_Doom.pagetic := 200;
            IF GVL_Doom.gamemode = GVL_DoomC.RETAIL THEN
                GVL_Doom.pagename := 'CREDIT';
            ELSE
                GVL_Doom.pagename := 'HELP2';
            END_IF
        END_IF
    5:
        GVL_Doom.fbGame.G_DeferedPlayDemo('demo3');
    6:
        // THE DEFINITIVE DOOM Special Edition demo
        GVL_Doom.fbGame.G_DeferedPlayDemo('demo4');
END_CASE
''', None),
("method", "D_StartTitle", '''METHOD D_StartTitle
''', '''GVL_Doom.gameaction := GVL_DoomC.GA_NOTHING;
GVL_Doom.demosequence := -1;
D_AdvanceDemo();
''', None),
("fb", "FB_DoomWad", '''// Reads the game file into memory, a piece per call, and finds its directory.
// The memory for the levels is behind it, in the same block.
FUNCTION_BLOCK FB_DoomWad
VAR_INPUT
    pLink : POINTER TO ST_DoomLink;
    sFile : STRING(80);
END_VAR
VAR_OUTPUT
    xReady : BOOL;
    udiError : UDINT; // runtime error code, 16#FFFF = this is not a WAD file, 16#FFFE = no memory
END_VAR
VAR CONSTANT
    PIECE : DINT := 262144;
    WAD_ROOM : DINT := 25165824; // for the file and the pictures that are made from it
    LEVEL_ROOM : DINT := 12582912;
    SAVE_ROOM : DINT := 1048576; // for one saved game
END_VAR
VAR
    pBlock : POINTER TO BYTE;
    hFile : POINTER TO BYTE;
    xOpen : BOOL;
    udiResult : UDINT;
    nPos : DINT;
    nGot : DINT;
    nTry : DINT;
    sPath : STRING(80);
    liTried : LINT;
    i : DINT;
END_VAR
''', '''IF xReady THEN
    RETURN;
END_IF
IF pBlock = 0 THEN
    udiResult := 0;
    pBlock := SysMemAllocData('DOOM', DINT_TO_UDINT(WAD_ROOM + LEVEL_ROOM + SAVE_ROOM), ADR(udiResult));
    IF pBlock = 0 THEN
        udiError := 16#FFFE;
        RETURN;
    END_IF
    pLink^.pWad := pBlock;
    pLink^.nWadMax := WAD_ROOM;
    GVL_Doom.pMemory := ADR(pBlock[WAD_ROOM]);
    GVL_Doom.nMemorySize := LEVEL_ROOM;
    GVL_Doom.pSaveRoom := ADR(pBlock[WAD_ROOM + LEVEL_ROOM]);
    GVL_Doom.nSaveRoom := SAVE_ROOM;
END_IF

IF NOT xOpen THEN
    // Not there yet? Try again every second
    IF LTIME_TO_LINT(LTIME()) - liTried < 1000000000 THEN
        RETURN;
    END_IF
    // The runtime may or may not allow full paths, so try all three ways
    IF nTry = 0 THEN
        sPath := sFile;
    ELSIF nTry = 1 THEN
        sPath := CONCAT('$$PlcLogic$$/', sFile);
    ELSE
        sPath := CONCAT('/var/opt/codesys/PlcLogic/', sFile);
    END_IF
    udiResult := 1;
    hFile := SysFileOpen(sPath, ACCESS_MODE.AM_READ, ADR(udiResult));
    IF udiResult <> 0 THEN
        udiError := udiResult;
        nTry := nTry + 1;
        IF nTry > 2 THEN
            nTry := 0;
            liTried := LTIME_TO_LINT(LTIME());
        END_IF
        RETURN;
    END_IF
    xOpen := TRUE;
    nPos := 0;
END_IF

// One piece; less than asked for means the end of the file
nGot := pLink^.nWadMax - nPos;
IF nGot > PIECE THEN
    nGot := PIECE;
END_IF
udiResult := 0;
nGot := TO_DINT(SysFileRead(hFile, ADR(pLink^.pWad[nPos]), DINT_TO_UDINT(nGot), ADR(udiResult)));
IF nGot > 0 THEN
    nPos := nPos + nGot;
END_IF
IF nGot < PIECE THEN
    udiResult := SysFileClose(hFile);
    xOpen := FALSE;
    liTried := LTIME_TO_LINT(LTIME());
    CheckFile();
END_IF
''', None),
("method", "CheckFile", '''// ---- is it a whole WAD file? Then tell the game
METHOD PRIVATE CheckFile
VAR
    pNumber : POINTER TO DINT;
    pLetter : POINTER TO BYTE;
    nLumps : DINT;
    nTable : DINT;
    n : DINT;
END_VAR
''', '''udiError := 16#FFFF;
IF (nPos < 28) OR (nPos >= pLink^.nWadMax) THEN
    RETURN;
END_IF
pLetter := pLink^.pWad;
IF (pLetter[1] <> 87) OR (pLetter[2] <> 65) OR (pLetter[3] <> 68) THEN
    RETURN; // xWAD
END_IF
pNumber := pLink^.pWad + 4;
nLumps := pNumber^;
pNumber := pLink^.pWad + 8;
nTable := pNumber^;
IF (nLumps < 1) OR (nLumps > 65535) OR (nTable < 12) OR (nTable > nPos - nLumps * 16) THEN
    RETURN;
END_IF
FOR n := 0 TO nLumps - 1 DO
    pNumber := ADR(pLink^.pWad[nTable + n * 16]);
    IF (pNumber[0] < 0) OR (pNumber[1] < 0) OR (pNumber[1] > nPos) OR (pNumber[0] > nPos - pNumber[1]) THEN
        RETURN;
    END_IF
END_FOR
FOR i := 0 TO 78 DO
    pLink^.arWadName[i] := sFile[i];
    IF sFile[i] = 0 THEN
        EXIT;
    END_IF
END_FOR
// The folder of the file, with the / at the end
GVL_Doom.sFolder := sPath;
n := 0;
FOR i := 0 TO 79 DO
    IF sPath[i] = 0 THEN
        EXIT;
    END_IF
    IF sPath[i] = 47 THEN
        n := i + 1;
    END_IF
END_FOR
GVL_Doom.sFolder[n] := 0;
pLink^.nLumps := nLumps;
pLink^.nLumpTable := nTable;
pLink^.nWadSize := nPos;
udiError := 0;
xReady := TRUE;
''', None),
("method", "FB_Exit", '''// ---- called by CODESYS before a download or reset: close the file, give the memory back
METHOD FB_Exit : BOOL
VAR_INPUT
    bInCopyCode : BOOL;
END_VAR
VAR
    udiClose : UDINT;
END_VAR
''', '''IF xOpen AND NOT bInCopyCode THEN
    udiClose := SysFileClose(hFile);
    xOpen := FALSE;
END_IF
IF (pBlock <> 0) AND NOT bInCopyCode THEN
    udiClose := SysMemFreeData('DOOM', pBlock);
    pBlock := 0;
    pLink^.pWad := 0;
    xReady := FALSE;
END_IF
FB_Exit := TRUE;
''', "BOOL"),
("fb", "FB_DoomWalk", '''// How the player walks, falls and dies.
// Translated from id Software's p_user.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomWalk
''', '''
''', None),
("method", "P_Thrust", '''// Moves the given origin along a given angle.
METHOD P_Thrust
VAR_INPUT
    player : POINTER TO player_t;
    angle : DWORD;
    move1 : DINT;
END_VAR
''', '''angle := SHR(angle, GVL_DoomC.ANGLETOFINESHIFT);
player^.mo^.momx := player^.mo^.momx + DoomMul(move1, GVL_Doom.arFinesine[2048 + DWORD_TO_DINT(angle)]);
player^.mo^.momy := player^.mo^.momy + DoomMul(move1, GVL_Doom.arFinesine[DWORD_TO_DINT(angle)]);
''', None),
("method", "P_CalcHeight", '''// Calculate the walking / running height adjustment
METHOD P_CalcHeight
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    angle : DINT;
    bob : DINT;
END_VAR
''', '''// Regular movement bobbing
// (needs to be calculated for gun swing
// even if not on ground)
// OPTIMIZE: tablify angle
// Note: a LUT allows for effects
// like a ramp with low health.
player^.bob := DoomMul(player^.mo^.momx, player^.mo^.momx) + DoomMul(player^.mo^.momy, player^.mo^.momy);
player^.bob := DoomShr(player^.bob, 2);
IF player^.bob > GVL_DoomC.MAXBOB THEN
    player^.bob := GVL_DoomC.MAXBOB;
END_IF
IF (player^.cheats AND GVL_DoomC.CF_NOMOMENTUM) <> 0 OR_ELSE NOT GVL_Doom.xOnground THEN
    player^.viewz := player^.mo^.z + GVL_DoomC.VIEWHEIGHT;
    IF player^.viewz > player^.mo^.ceilingz - 4 * GVL_DoomC.FRACUNIT THEN
        player^.viewz := player^.mo^.ceilingz - 4 * GVL_DoomC.FRACUNIT;
    END_IF
    player^.viewz := player^.mo^.z + player^.viewheight;
    RETURN;
END_IF
angle := DWORD_TO_DINT(DINT_TO_DWORD(GVL_DoomC.FINEANGLES / 20 * GVL_Doom.leveltime) AND 16#1FFF);
bob := DoomMul(player^.bob / 2, GVL_Doom.arFinesine[angle]);
// move viewheight
IF player^.playerstate = GVL_DoomC.PST_LIVE THEN
    player^.viewheight := player^.viewheight + player^.deltaviewheight;
    IF player^.viewheight > GVL_DoomC.VIEWHEIGHT THEN
        player^.viewheight := GVL_DoomC.VIEWHEIGHT;
        player^.deltaviewheight := 0;
    END_IF
    IF player^.viewheight < GVL_DoomC.VIEWHEIGHT / 2 THEN
        player^.viewheight := GVL_DoomC.VIEWHEIGHT / 2;
        IF player^.deltaviewheight <= 0 THEN
            player^.deltaviewheight := 1;
        END_IF
    END_IF
    IF player^.deltaviewheight <> 0 THEN
        player^.deltaviewheight := player^.deltaviewheight + GVL_DoomC.FRACUNIT / 4;
        IF player^.deltaviewheight = 0 THEN
            player^.deltaviewheight := 1;
        END_IF
    END_IF
END_IF
player^.viewz := player^.mo^.z + player^.viewheight + bob;
IF player^.viewz > player^.mo^.ceilingz - 4 * GVL_DoomC.FRACUNIT THEN
    player^.viewz := player^.mo^.ceilingz - 4 * GVL_DoomC.FRACUNIT;
END_IF
''', None),
("method", "P_MovePlayer", '''METHOD P_MovePlayer
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    cmd : POINTER TO ticcmd_t;
END_VAR
''', '''cmd := ADR(player^.cmd);
player^.mo^.angle := player^.mo^.angle + DINT_TO_DWORD(INT_TO_DINT(cmd^.angleturn) * GVL_DoomC.FRACUNIT);
// Do not let the player control movement
// if not onground.
GVL_Doom.xOnground := player^.mo^.z <= player^.mo^.floorz;
IF cmd^.forwardmove <> 0 AND_THEN GVL_Doom.xOnground THEN
    P_Thrust(player, player^.mo^.angle, SINT_TO_DINT(cmd^.forwardmove) * 2048);
END_IF
IF cmd^.sidemove <> 0 AND_THEN GVL_Doom.xOnground THEN
    P_Thrust(player, player^.mo^.angle - GVL_DoomC.ANG90, SINT_TO_DINT(cmd^.sidemove) * 2048);
END_IF
IF (cmd^.forwardmove <> 0 OR_ELSE cmd^.sidemove <> 0) AND_THEN player^.mo^.state = ADR(GVL_Doom.arStates[GVL_DoomC.S_PLAY]) THEN
    GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_RUN1);
END_IF
''', None),
("method", "P_DeathThink", '''// Fall on your face when dying.
// Decrease POV height to floor height.
METHOD P_DeathThink
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    angle : DWORD;
    delta : DWORD;
END_VAR
''', '''GVL_Doom.fbWeapons.P_MovePsprites(player);
// fall to the ground
IF player^.viewheight > 6 * GVL_DoomC.FRACUNIT THEN
    player^.viewheight := player^.viewheight - GVL_DoomC.FRACUNIT;
END_IF
IF player^.viewheight < 6 * GVL_DoomC.FRACUNIT THEN
    player^.viewheight := 6 * GVL_DoomC.FRACUNIT;
END_IF
player^.deltaviewheight := 0;
GVL_Doom.xOnground := player^.mo^.z <= player^.mo^.floorz;
P_CalcHeight(player);
IF player^.attacker <> 0 AND_THEN player^.attacker <> player^.mo THEN
    angle := GVL_Doom.fbGeometry.R_PointToAngle2(player^.mo^.x, player^.mo^.y, player^.attacker^.x, player^.attacker^.y);
    delta := angle - player^.mo^.angle;
    IF delta < GVL_DoomC.ANG5 OR_ELSE delta > 16#FC71C71D THEN
        // Looking at killer,
        // so fade damage flash down.
        player^.mo^.angle := angle;
        IF player^.damagecount <> 0 THEN
            player^.damagecount := player^.damagecount - 1;
        END_IF
    ELSIF delta < GVL_DoomC.ANG180 THEN
        player^.mo^.angle := player^.mo^.angle + GVL_DoomC.ANG5;
    ELSE
        player^.mo^.angle := player^.mo^.angle - GVL_DoomC.ANG5;
    END_IF
ELSIF player^.damagecount <> 0 THEN
    player^.damagecount := player^.damagecount - 1;
END_IF
IF (player^.cmd.buttons AND GVL_DoomC.BT_USE) <> 0 THEN
    player^.playerstate := GVL_DoomC.PST_REBORN;
END_IF
''', None),
("method", "P_PlayerThink", '''METHOD P_PlayerThink
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    cmd : POINTER TO ticcmd_t;
    newweapon : DINT;
END_VAR
''', '''// fixme: do this in the cheat code
IF (player^.cheats AND GVL_DoomC.CF_NOCLIP) <> 0 THEN
    player^.mo^.flags := player^.mo^.flags OR GVL_DoomC.MF_NOCLIP;
ELSE
    player^.mo^.flags := player^.mo^.flags AND NOT GVL_DoomC.MF_NOCLIP;
END_IF
// chain saw run forward
cmd := ADR(player^.cmd);
IF (player^.mo^.flags AND GVL_DoomC.MF_JUSTATTACKED) <> 0 THEN
    cmd^.angleturn := 0;
    cmd^.forwardmove := 100;
    cmd^.sidemove := 0;
    player^.mo^.flags := player^.mo^.flags AND NOT GVL_DoomC.MF_JUSTATTACKED;
END_IF
IF player^.playerstate = GVL_DoomC.PST_DEAD THEN
    P_DeathThink(player);
    RETURN;
END_IF
// Move around.
// Reactiontime is used to prevent movement
// for a bit after a teleport.
IF player^.mo^.reactiontime <> 0 THEN
    player^.mo^.reactiontime := player^.mo^.reactiontime - 1;
ELSE
    P_MovePlayer(player);
END_IF
P_CalcHeight(player);
IF player^.mo^.subsector^.sector^.special <> 0 THEN
    GVL_Doom.fbSpecials.P_PlayerInSpecialSector(player);
END_IF
// Check for weapon change.
// A special event has no other buttons.
IF (cmd^.buttons AND GVL_DoomC.BT_SPECIAL) <> 0 THEN
    cmd^.buttons := 0;
END_IF
IF (cmd^.buttons AND GVL_DoomC.BT_CHANGE) <> 0 THEN
    // The actual changing of the weapon is done
    // when the weapon psprite can do it
    // (read: not in the middle of an attack).
    newweapon := DWORD_TO_DINT(SHR(cmd^.buttons AND GVL_DoomC.BT_WEAPONMASK, GVL_DoomC.BT_WEAPONSHIFT));
    IF newweapon = GVL_DoomC.WP_FIST AND_THEN player^.arxWeaponowned[GVL_DoomC.WP_CHAINSAW] AND_THEN NOT (player^.readyweapon = GVL_DoomC.WP_CHAINSAW AND_THEN player^.arPowers[GVL_DoomC.PW_STRENGTH] <> 0) THEN
        newweapon := GVL_DoomC.WP_CHAINSAW;
    END_IF
    IF GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL AND_THEN newweapon = GVL_DoomC.WP_SHOTGUN AND_THEN player^.arxWeaponowned[GVL_DoomC.WP_SUPERSHOTGUN] AND_THEN player^.readyweapon <> GVL_DoomC.WP_SUPERSHOTGUN THEN
        newweapon := GVL_DoomC.WP_SUPERSHOTGUN;
    END_IF
    IF player^.arxWeaponowned[newweapon] AND_THEN newweapon <> player^.readyweapon THEN
        // Do not go to plasma or BFG in shareware,
        // even if cheated.
        IF (newweapon <> GVL_DoomC.WP_PLASMA AND_THEN newweapon <> GVL_DoomC.WP_BFG) OR_ELSE GVL_Doom.gamemode <> GVL_DoomC.SHAREWARE THEN
            player^.pendingweapon := newweapon;
        END_IF
    END_IF
END_IF
// check for use
IF (cmd^.buttons AND GVL_DoomC.BT_USE) <> 0 THEN
    IF player^.usedown = 0 THEN
        GVL_Doom.fbMoves.P_UseLines(player);
        player^.usedown := 1;
    END_IF
ELSE
    player^.usedown := 0;
END_IF
// cycle psprites
GVL_Doom.fbWeapons.P_MovePsprites(player);
// Counters, time dependend power ups.
// Strength counts up to diminish fade.
IF player^.arPowers[GVL_DoomC.PW_STRENGTH] <> 0 THEN
    player^.arPowers[GVL_DoomC.PW_STRENGTH] := player^.arPowers[GVL_DoomC.PW_STRENGTH] + 1;
END_IF
IF player^.arPowers[GVL_DoomC.PW_INVULNERABILITY] <> 0 THEN
    player^.arPowers[GVL_DoomC.PW_INVULNERABILITY] := player^.arPowers[GVL_DoomC.PW_INVULNERABILITY] - 1;
END_IF
IF player^.arPowers[GVL_DoomC.PW_INVISIBILITY] <> 0 THEN
    player^.arPowers[GVL_DoomC.PW_INVISIBILITY] := player^.arPowers[GVL_DoomC.PW_INVISIBILITY] - 1;
    IF player^.arPowers[GVL_DoomC.PW_INVISIBILITY] = 0 THEN
        player^.mo^.flags := player^.mo^.flags AND NOT GVL_DoomC.MF_SHADOW;
    END_IF
END_IF
IF player^.arPowers[GVL_DoomC.PW_INFRARED] <> 0 THEN
    player^.arPowers[GVL_DoomC.PW_INFRARED] := player^.arPowers[GVL_DoomC.PW_INFRARED] - 1;
END_IF
IF player^.arPowers[GVL_DoomC.PW_IRONFEET] <> 0 THEN
    player^.arPowers[GVL_DoomC.PW_IRONFEET] := player^.arPowers[GVL_DoomC.PW_IRONFEET] - 1;
END_IF
IF player^.damagecount <> 0 THEN
    player^.damagecount := player^.damagecount - 1;
END_IF
IF player^.bonuscount <> 0 THEN
    player^.bonuscount := player^.bonuscount - 1;
END_IF
// Handling colormaps.
IF player^.arPowers[GVL_DoomC.PW_INVULNERABILITY] <> 0 THEN
    IF player^.arPowers[GVL_DoomC.PW_INVULNERABILITY] > 128 OR_ELSE DWORD_TO_DINT(DINT_TO_DWORD(player^.arPowers[GVL_DoomC.PW_INVULNERABILITY]) AND 8) <> 0 THEN
        player^.fixedcolormap := GVL_DoomC.INVERSECOLORMAP;
    ELSE
        player^.fixedcolormap := 0;
    END_IF
ELSIF player^.arPowers[GVL_DoomC.PW_INFRARED] <> 0 THEN
    IF player^.arPowers[GVL_DoomC.PW_INFRARED] > 128 OR_ELSE DWORD_TO_DINT(DINT_TO_DWORD(player^.arPowers[GVL_DoomC.PW_INFRARED]) AND 8) <> 0 THEN
        // almost full bright
        player^.fixedcolormap := 1;
    ELSE
        player^.fixedcolormap := 0;
    END_IF
ELSE
    player^.fixedcolormap := 0;
END_IF
''', None),
("fb", "FB_DoomWeapons", '''// The weapons of the player.
// Translated from id Software's p_pspr.c (GPL version 2), with the names and
// most comments of the original
FUNCTION_BLOCK FB_DoomWeapons
''', '''
''', None),
("method", "P_SetPsprite", '''{attribute 'estimated-stack-usage' := '8000'}
METHOD P_SetPsprite
VAR_INPUT
    player : POINTER TO player_t;
    position : DINT;
    stnum : DINT;
END_VAR
VAR
    psp : POINTER TO pspdef_t;
    state : POINTER TO state_t;
END_VAR
''', '''psp := ADR(player^.arPsprites[position]);
REPEAT
    IF stnum = 0 THEN
        // object removed itself
        psp^.state := 0;
        EXIT;
    END_IF
    state := ADR(GVL_Doom.arStates[stnum]);
    psp^.state := state;
    // could be 0
    psp^.tics := state^.tics;
    IF state^.misc1 <> 0 THEN
        // coordinate set
        psp^.sx := state^.misc1 * GVL_DoomC.FRACUNIT;
        psp^.sy := state^.misc2 * GVL_DoomC.FRACUNIT;
    END_IF
    // Call action routine.
    // Modified handling.
    IF state^.act <> 0 THEN
        GVL_Doom.fbActions.RunWeapon(state^.act, player, psp);
        IF psp^.state = 0 THEN
            EXIT;
        END_IF
    END_IF
    stnum := psp^.state^.nextstate;
UNTIL NOT (psp^.tics = 0)
END_REPEAT
''', None),
("method", "P_BringUpWeapon", '''// Starts bringing the pending weapon up
// from the bottom of the screen.
// Uses player
METHOD P_BringUpWeapon
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    newstate : DINT;
END_VAR
''', '''IF player^.pendingweapon = GVL_DoomC.WP_NOCHANGE THEN
    player^.pendingweapon := player^.readyweapon;
END_IF
IF player^.pendingweapon = GVL_DoomC.WP_CHAINSAW THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_SAWUP);
END_IF
newstate := GVL_Doom.arWeaponinfo[player^.pendingweapon].upstate;
player^.pendingweapon := GVL_DoomC.WP_NOCHANGE;
player^.arPsprites[GVL_DoomC.PS_WEAPON].sy := GVL_DoomC.WEAPONBOTTOM;
P_SetPsprite(player, GVL_DoomC.PS_WEAPON, newstate);
''', None),
("method", "P_CheckAmmo", '''// Returns true if there is enough ammo to shoot.
// If not, selects the next weapon to use.
METHOD P_CheckAmmo : BOOL
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    ammo : DINT;
    count : DINT;
END_VAR
''', '''ammo := GVL_Doom.arWeaponinfo[player^.readyweapon].ammo;
// Minimal amount for one shot varies.
IF player^.readyweapon = GVL_DoomC.WP_BFG THEN
    count := GVL_DoomC.DEH_BFG_CELLS_PER_SHOT;
ELSIF player^.readyweapon = GVL_DoomC.WP_SUPERSHOTGUN THEN
    // Double barrel.
    count := 2;
ELSE
    // Regular.
    count := 1;
END_IF
// Some do not need ammunition anyway.
// Return if current ammunition sufficient.
IF ammo = GVL_DoomC.AM_NOAMMO OR_ELSE player^.arAmmo[ammo] >= count THEN
    P_CheckAmmo := TRUE;
    RETURN;
END_IF
// Out of ammo, pick a weapon to change to.
// Preferences are set here.
REPEAT
    IF player^.arxWeaponowned[GVL_DoomC.WP_PLASMA] AND_THEN player^.arAmmo[GVL_DoomC.AM_CELL] <> 0 AND_THEN GVL_Doom.gamemode <> GVL_DoomC.SHAREWARE THEN
        player^.pendingweapon := GVL_DoomC.WP_PLASMA;
    ELSIF player^.arxWeaponowned[GVL_DoomC.WP_SUPERSHOTGUN] AND_THEN player^.arAmmo[GVL_DoomC.AM_SHELL] > 2 AND_THEN GVL_Doom.gamemode = GVL_DoomC.COMMERCIAL THEN
        player^.pendingweapon := GVL_DoomC.WP_SUPERSHOTGUN;
    ELSIF player^.arxWeaponowned[GVL_DoomC.WP_CHAINGUN] AND_THEN player^.arAmmo[GVL_DoomC.AM_CLIP] <> 0 THEN
        player^.pendingweapon := GVL_DoomC.WP_CHAINGUN;
    ELSIF player^.arxWeaponowned[GVL_DoomC.WP_SHOTGUN] AND_THEN player^.arAmmo[GVL_DoomC.AM_SHELL] <> 0 THEN
        player^.pendingweapon := GVL_DoomC.WP_SHOTGUN;
    ELSIF player^.arAmmo[GVL_DoomC.AM_CLIP] <> 0 THEN
        player^.pendingweapon := GVL_DoomC.WP_PISTOL;
    ELSIF player^.arxWeaponowned[GVL_DoomC.WP_CHAINSAW] THEN
        player^.pendingweapon := GVL_DoomC.WP_CHAINSAW;
    ELSIF player^.arxWeaponowned[GVL_DoomC.WP_MISSILE] AND_THEN player^.arAmmo[GVL_DoomC.AM_MISL] <> 0 THEN
        player^.pendingweapon := GVL_DoomC.WP_MISSILE;
    ELSIF player^.arxWeaponowned[GVL_DoomC.WP_BFG] AND_THEN player^.arAmmo[GVL_DoomC.AM_CELL] > 40 AND_THEN GVL_Doom.gamemode <> GVL_DoomC.SHAREWARE THEN
        player^.pendingweapon := GVL_DoomC.WP_BFG;
    ELSE
        // If everything fails.
        player^.pendingweapon := GVL_DoomC.WP_FIST;
    END_IF
UNTIL NOT (player^.pendingweapon = GVL_DoomC.WP_NOCHANGE)
END_REPEAT
// Now set appropriate weapon overlay.
P_SetPsprite(player, GVL_DoomC.PS_WEAPON, GVL_Doom.arWeaponinfo[player^.readyweapon].downstate);
P_CheckAmmo := FALSE;
''', "BOOL"),
("method", "P_FireWeapon", '''// P_FireWeapon.
METHOD P_FireWeapon
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    newstate : DINT;
END_VAR
''', '''IF NOT P_CheckAmmo(player) THEN
    RETURN;
END_IF
GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_ATK1);
newstate := GVL_Doom.arWeaponinfo[player^.readyweapon].atkstate;
P_SetPsprite(player, GVL_DoomC.PS_WEAPON, newstate);
GVL_Doom.fbEnemies.P_NoiseAlert(player^.mo, player^.mo);
''', None),
("method", "P_DropWeapon", '''// Player died, so put the weapon away.
METHOD P_DropWeapon
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
''', '''P_SetPsprite(player, GVL_DoomC.PS_WEAPON, GVL_Doom.arWeaponinfo[player^.readyweapon].downstate);
''', None),
("method", "A_WeaponReady", '''// The player can fire the weapon
// or change to another weapon at this time.
// Follows after getting weapon up,
// or after previous attack/fire sequence.
METHOD A_WeaponReady
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
VAR
    newstate : DINT;
    angle : DINT;
END_VAR
''', '''// get out of attack state
IF player^.mo^.state = ADR(GVL_Doom.arStates[GVL_DoomC.S_PLAY_ATK1]) OR_ELSE player^.mo^.state = ADR(GVL_Doom.arStates[GVL_DoomC.S_PLAY_ATK2]) THEN
    GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY);
END_IF
IF player^.readyweapon = GVL_DoomC.WP_CHAINSAW AND_THEN psp^.state = ADR(GVL_Doom.arStates[GVL_DoomC.S_SAW]) THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_SAWIDL);
END_IF
// check for change
// if player is dead, put the weapon away
IF player^.pendingweapon <> GVL_DoomC.WP_NOCHANGE OR_ELSE player^.health = 0 THEN
    // change weapon
    // (pending weapon should allready be validated)
    newstate := GVL_Doom.arWeaponinfo[player^.readyweapon].downstate;
    P_SetPsprite(player, GVL_DoomC.PS_WEAPON, newstate);
    RETURN;
END_IF
// check for fire
// the missile launcher and bfg do not auto fire
IF (player^.cmd.buttons AND GVL_DoomC.BT_ATTACK) <> 0 THEN
    IF player^.attackdown = 0 OR_ELSE (player^.readyweapon <> GVL_DoomC.WP_MISSILE AND_THEN player^.readyweapon <> GVL_DoomC.WP_BFG) THEN
        player^.attackdown := 1;
        P_FireWeapon(player);
        RETURN;
    END_IF
ELSE
    player^.attackdown := 0;
END_IF
// bob the weapon based on movement speed
angle := DWORD_TO_DINT(DINT_TO_DWORD(128 * GVL_Doom.leveltime) AND 16#1FFF);
psp^.sx := GVL_DoomC.FRACUNIT + DoomMul(player^.bob, GVL_Doom.arFinesine[2048 + angle]);
angle := DWORD_TO_DINT(DINT_TO_DWORD(angle) AND 16#FFF);
psp^.sy := GVL_DoomC.WEAPONTOP + DoomMul(player^.bob, GVL_Doom.arFinesine[angle]);
''', None),
("method", "A_ReFire", '''// The player can re-fire the weapon
// without lowering it entirely.
METHOD A_ReFire
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''// check for fire
// (if a weaponchange is pending, let it go through instead)
IF (player^.cmd.buttons AND GVL_DoomC.BT_ATTACK) <> 0 AND_THEN player^.pendingweapon = GVL_DoomC.WP_NOCHANGE AND_THEN player^.health <> 0 THEN
    player^.refire := player^.refire + 1;
    P_FireWeapon(player);
ELSE
    player^.refire := 0;
    P_CheckAmmo(player);
END_IF
''', None),
("method", "A_CheckReload", '''METHOD A_CheckReload
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''P_CheckAmmo(player);
''', None),
("method", "A_Lower", '''// Lowers current weapon,
// and changes weapon at bottom.
METHOD A_Lower
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''psp^.sy := psp^.sy + GVL_DoomC.LOWERSPEED;
// Is already down.
IF psp^.sy < GVL_DoomC.WEAPONBOTTOM THEN
    RETURN;
END_IF
// Player is dead.
IF player^.playerstate = GVL_DoomC.PST_DEAD THEN
    psp^.sy := GVL_DoomC.WEAPONBOTTOM;
    // don't bring weapon back up
    RETURN;
END_IF
// The old weapon has been lowered off the screen,
// so change the weapon and start raising it
IF player^.health = 0 THEN
    // Player is dead, so keep the weapon off screen.
    P_SetPsprite(player, GVL_DoomC.PS_WEAPON, GVL_DoomC.S_NULL);
    RETURN;
END_IF
player^.readyweapon := player^.pendingweapon;
P_BringUpWeapon(player);
''', None),
("method", "A_Raise", '''METHOD A_Raise
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
VAR
    newstate : DINT;
END_VAR
''', '''psp^.sy := psp^.sy - GVL_DoomC.RAISESPEED;
IF psp^.sy > GVL_DoomC.WEAPONTOP THEN
    RETURN;
END_IF
psp^.sy := GVL_DoomC.WEAPONTOP;
// The weapon has been raised all the way,
// so change to the ready state.
newstate := GVL_Doom.arWeaponinfo[player^.readyweapon].readystate;
P_SetPsprite(player, GVL_DoomC.PS_WEAPON, newstate);
''', None),
("method", "A_GunFlash", '''METHOD A_GunFlash
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_ATK2);
P_SetPsprite(player, GVL_DoomC.PS_FLASH, GVL_Doom.arWeaponinfo[player^.readyweapon].flashstate);
''', None),
("method", "A_Punch", '''// WEAPON ATTACKS
METHOD A_Punch
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
VAR
    angle : DWORD;
    damage : DINT;
    slope : DINT;
END_VAR
''', '''damage := (GVL_Doom.fbDice.P_Random() MOD 10 + 1) * 2;
IF player^.arPowers[GVL_DoomC.PW_STRENGTH] <> 0 THEN
    damage := damage * 10;
END_IF
angle := player^.mo^.angle;
angle := angle + DINT_TO_DWORD(GVL_Doom.fbDice.P_SubRandom() * 262144);
slope := GVL_Doom.fbMoves.P_AimLineAttack(player^.mo, angle, GVL_DoomC.MELEERANGE);
GVL_Doom.fbMoves.P_LineAttack(player^.mo, angle, GVL_DoomC.MELEERANGE, slope, damage);
// turn to face target
IF GVL_Doom.linetarget <> 0 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_PUNCH);
    player^.mo^.angle := GVL_Doom.fbGeometry.R_PointToAngle2(player^.mo^.x, player^.mo^.y, GVL_Doom.linetarget^.x, GVL_Doom.linetarget^.y);
END_IF
''', None),
("method", "A_Saw", '''METHOD A_Saw
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
VAR
    angle : DWORD;
    damage : DINT;
    slope : DINT;
    dwT1 : DWORD;
    dwT2 : DWORD;
    dwT3 : DWORD;
END_VAR
''', '''damage := 2 * (GVL_Doom.fbDice.P_Random() MOD 10 + 1);
angle := player^.mo^.angle;
angle := angle + DINT_TO_DWORD(GVL_Doom.fbDice.P_SubRandom() * 262144);
// use meleerange + 1 se the puff doesn't skip the flash
slope := GVL_Doom.fbMoves.P_AimLineAttack(player^.mo, angle, GVL_DoomC.MELEERANGE + 1);
GVL_Doom.fbMoves.P_LineAttack(player^.mo, angle, GVL_DoomC.MELEERANGE + 1, slope, damage);
IF GVL_Doom.linetarget = 0 THEN
    GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_SAWFUL);
    RETURN;
END_IF
GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_SAWHIT);
// turn to face target
angle := GVL_Doom.fbGeometry.R_PointToAngle2(player^.mo^.x, player^.mo^.y, GVL_Doom.linetarget^.x, GVL_Doom.linetarget^.y);
dwT1 := angle - player^.mo^.angle;
IF dwT1 > GVL_DoomC.ANG180 THEN
    dwT2 := angle - player^.mo^.angle;
    IF DWORD_TO_DINT(dwT2) < -53687091 THEN
        player^.mo^.angle := angle + GVL_DoomC.ANG90 / 21;
    ELSE
        player^.mo^.angle := player^.mo^.angle - GVL_DoomC.ANG90 / 20;
    END_IF
ELSE
    dwT3 := angle - player^.mo^.angle;
    IF dwT3 > GVL_DoomC.ANG90 / 20 THEN
        player^.mo^.angle := angle - GVL_DoomC.ANG90 / 21;
    ELSE
        player^.mo^.angle := player^.mo^.angle + GVL_DoomC.ANG90 / 20;
    END_IF
END_IF
player^.mo^.flags := player^.mo^.flags OR GVL_DoomC.MF_JUSTATTACKED;
''', None),
("method", "DecreaseAmmo", '''// Doom does not check the bounds of the ammo array.  As a result,
// it is possible to use an ammo type > 4 that overflows into the
// maxammo array and affects that instead.  Through dehacked, for
// example, it is possible to make a weapon that decreases the max
// number of ammo for another weapon.  Emulate this.
METHOD DecreaseAmmo
VAR_INPUT
    player : POINTER TO player_t;
    ammonum : DINT;
    amount : DINT;
END_VAR
''', '''IF ammonum < GVL_DoomC.NUMAMMO THEN
    player^.arAmmo[ammonum] := player^.arAmmo[ammonum] - amount;
ELSE
    player^.arMaxammo[ammonum - GVL_DoomC.NUMAMMO] := player^.arMaxammo[ammonum - GVL_DoomC.NUMAMMO] - amount;
END_IF
''', None),
("method", "A_FireMissile", '''METHOD A_FireMissile
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, 1);
GVL_Doom.fbThings.P_SpawnPlayerMissile(player^.mo, GVL_DoomC.MT_ROCKET);
''', None),
("method", "A_FireBFG", '''METHOD A_FireBFG
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, GVL_DoomC.DEH_BFG_CELLS_PER_SHOT);
GVL_Doom.fbThings.P_SpawnPlayerMissile(player^.mo, GVL_DoomC.MT_BFG);
''', None),
("method", "A_FirePlasma", '''METHOD A_FirePlasma
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, 1);
P_SetPsprite(player, GVL_DoomC.PS_FLASH, GVL_Doom.arWeaponinfo[player^.readyweapon].flashstate + DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 1));
GVL_Doom.fbThings.P_SpawnPlayerMissile(player^.mo, GVL_DoomC.MT_PLASMA);
''', None),
("method", "P_BulletSlope", '''METHOD P_BulletSlope
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    an : DWORD;
END_VAR
''', '''// see which target is to be aimed at
an := mo^.angle;
GVL_Doom.bulletslope := GVL_Doom.fbMoves.P_AimLineAttack(mo, an, 1024 * GVL_DoomC.FRACUNIT);
IF GVL_Doom.linetarget = 0 THEN
    an := an + 16#4000000;
    GVL_Doom.bulletslope := GVL_Doom.fbMoves.P_AimLineAttack(mo, an, 1024 * GVL_DoomC.FRACUNIT);
    IF GVL_Doom.linetarget = 0 THEN
        an := an - 16#8000000;
        GVL_Doom.bulletslope := GVL_Doom.fbMoves.P_AimLineAttack(mo, an, 1024 * GVL_DoomC.FRACUNIT);
    END_IF
END_IF
''', None),
("method", "P_GunShot", '''METHOD P_GunShot
VAR_INPUT
    mo : POINTER TO mobj_t;
    xAccurate : BOOL;
END_VAR
VAR
    angle : DWORD;
    damage : DINT;
END_VAR
''', '''damage := 5 * (GVL_Doom.fbDice.P_Random() MOD 3 + 1);
angle := mo^.angle;
IF NOT xAccurate THEN
    angle := angle + DINT_TO_DWORD(GVL_Doom.fbDice.P_SubRandom() * 262144);
END_IF
GVL_Doom.fbMoves.P_LineAttack(mo, angle, GVL_DoomC.MISSILERANGE, GVL_Doom.bulletslope, damage);
''', None),
("method", "A_FirePistol", '''METHOD A_FirePistol
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_PISTOL);
GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_ATK2);
DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, 1);
P_SetPsprite(player, GVL_DoomC.PS_FLASH, GVL_Doom.arWeaponinfo[player^.readyweapon].flashstate);
P_BulletSlope(player^.mo);
P_GunShot(player^.mo, player^.refire = 0);
''', None),
("method", "A_FireShotgun", '''METHOD A_FireShotgun
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_SHOTGN);
GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_ATK2);
DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, 1);
P_SetPsprite(player, GVL_DoomC.PS_FLASH, GVL_Doom.arWeaponinfo[player^.readyweapon].flashstate);
P_BulletSlope(player^.mo);
FOR i := 0 TO 6 DO
    P_GunShot(player^.mo, FALSE);
END_FOR
''', None),
("method", "A_FireShotgun2", '''METHOD A_FireShotgun2
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
VAR
    i : DINT;
    angle : DWORD;
    damage : DINT;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_DSHTGN);
GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_ATK2);
DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, 2);
P_SetPsprite(player, GVL_DoomC.PS_FLASH, GVL_Doom.arWeaponinfo[player^.readyweapon].flashstate);
P_BulletSlope(player^.mo);
FOR i := 0 TO 19 DO
    damage := 5 * (GVL_Doom.fbDice.P_Random() MOD 3 + 1);
    angle := player^.mo^.angle;
    angle := angle + DINT_TO_DWORD(GVL_Doom.fbDice.P_SubRandom() * 524288);
    GVL_Doom.fbMoves.P_LineAttack(player^.mo, angle, GVL_DoomC.MISSILERANGE, GVL_Doom.bulletslope + GVL_Doom.fbDice.P_SubRandom() * 32, damage);
END_FOR
''', None),
("method", "A_FireCGun", '''METHOD A_FireCGun
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_PISTOL);
IF player^.arAmmo[GVL_Doom.arWeaponinfo[player^.readyweapon].ammo] = 0 THEN
    RETURN;
END_IF
GVL_Doom.fbThings.P_SetMobjState(player^.mo, GVL_DoomC.S_PLAY_ATK2);
DecreaseAmmo(player, GVL_Doom.arWeaponinfo[player^.readyweapon].ammo, 1);
P_SetPsprite(player, GVL_DoomC.PS_FLASH, GVL_Doom.arWeaponinfo[player^.readyweapon].flashstate + (psp^.state^.nIndex - GVL_DoomC.S_CHAIN1));
P_BulletSlope(player^.mo);
P_GunShot(player^.mo, player^.refire = 0);
''', None),
("method", "A_Light0", '''// ?
METHOD A_Light0
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''player^.extralight := 0;
''', None),
("method", "A_Light1", '''METHOD A_Light1
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''player^.extralight := 1;
''', None),
("method", "A_Light2", '''METHOD A_Light2
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''player^.extralight := 2;
''', None),
("method", "A_BFGSpray", '''// Spawn a BFG explosion on every monster in view
METHOD A_BFGSpray
VAR_INPUT
    mo : POINTER TO mobj_t;
END_VAR
VAR
    i : DINT;
    j : DINT;
    damage : DINT;
    an : DWORD;
END_VAR
''', '''// offset angles from its attack angle
FOR i := 0 TO 39 DO
    an := mo^.angle - GVL_DoomC.ANG90 / 2 + GVL_DoomC.ANG90 / 16#28 * DINT_TO_DWORD(i);
    // mo->target is the originator (player)
    // of the missile
    GVL_Doom.fbMoves.P_AimLineAttack(mo^.target, an, 1024 * GVL_DoomC.FRACUNIT);
    IF GVL_Doom.linetarget = 0 THEN
        CONTINUE;
    END_IF
    GVL_Doom.fbThings.P_SpawnMobj(GVL_Doom.linetarget^.x, GVL_Doom.linetarget^.y, GVL_Doom.linetarget^.z + DoomShr(GVL_Doom.linetarget^.height, 2), GVL_DoomC.MT_EXTRABFG);
    damage := 0;
    FOR j := 0 TO 14 DO
        damage := damage + (DWORD_TO_DINT(DINT_TO_DWORD(GVL_Doom.fbDice.P_Random()) AND 7) + 1);
    END_FOR
    GVL_Doom.fbDamage.P_DamageMobj(GVL_Doom.linetarget, mo^.target, mo^.target, damage);
END_FOR
''', None),
("method", "A_BFGsound", '''METHOD A_BFGsound
VAR_INPUT
    player : POINTER TO player_t;
    psp : POINTER TO pspdef_t;
END_VAR
''', '''GVL_Doom.fbSounds.S_StartSound(ADR(player^.mo^), GVL_DoomC.SFX_BFG);
''', None),
("method", "P_SetupPsprites", '''// Called at start of level for each player.
METHOD P_SetupPsprites
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    i : DINT;
END_VAR
''', '''// remove all psprites
FOR i := 0 TO GVL_DoomC.NUMPSPRITES - 1 DO
    player^.arPsprites[i].state := 0;
END_FOR
// spawn the gun
player^.pendingweapon := player^.readyweapon;
P_BringUpWeapon(player);
''', None),
("method", "P_MovePsprites", '''// Called every tic by player thinking routine.
METHOD P_MovePsprites
VAR_INPUT
    player : POINTER TO player_t;
END_VAR
VAR
    i : DINT;
    psp : POINTER TO pspdef_t;
    state : POINTER TO state_t;
END_VAR
''', '''psp := ADR(player^.arPsprites[0]);
i := 0;
WHILE i < GVL_DoomC.NUMPSPRITES DO
    // a null state means not active
    state := psp^.state;
    IF state <> 0 THEN
        // drop tic count and possibly change state
        // a -1 tic count never changes
        IF psp^.tics <> -1 THEN
            psp^.tics := psp^.tics - 1;
            IF psp^.tics = 0 THEN
                P_SetPsprite(player, i, psp^.state^.nextstate);
            END_IF
        END_IF
    END_IF
    i := i + 1;
    psp := ADR(psp[1]);
END_WHILE
player^.arPsprites[GVL_DoomC.PS_FLASH].sx := player^.arPsprites[GVL_DoomC.PS_WEAPON].sx;
player^.arPsprites[GVL_DoomC.PS_FLASH].sy := player^.arPsprites[GVL_DoomC.PS_WEAPON].sy;
''', None),
("prg", "PRG_DoomGame", '''// Runs DOOM: the whole game is Structured Text. It only needs the game file.
PROGRAM PRG_DoomGame
VAR
    sWad : STRING(80) := 'doom1.wad'; // in /var/opt/codesys/PlcLogic
    diResult : DINT; // 1 = running, 0 = no game file yet, -2 = DOOM stopped, see sError
    sError : STRING(80);
    rStepMs : REAL; // time for the last step of the game
    rStepMaxMs : REAL; // the longest one, that is the start of a level
    rRenderMs : REAL; // time for the last picture
    rAverageMs : REAL;
    rMaxMs : REAL;
    xResetMax : BOOL;
    fbClock : FB_DoomClock;
    fbWad : FB_DoomWad;
    fbScreen : FB_DoomScreen;
    pLink : POINTER TO ST_DoomLink;
    ltStart : LTIME;
    ltUsed : LTIME;
END_VAR
''', '''pLink := ADR(GVL_Doom.stLink);
fbWad(pLink := pLink, sFile := sWad);
IF NOT fbWad.xReady THEN
    diResult := 0;
    RETURN;
END_IF
fbClock(pLink := pLink);
diResult := 1;
IF NOT GVL_Doom.fbEngine.xReady THEN
    GVL_Doom.fbEngine.Prepare();
ELSIF NOT fbScreen.xReady THEN
    fbScreen.Prepare(pLink);
ELSIF pLink^.nState = 2 THEN
    // Time for the next step of the game?
    IF fbClock.xDue THEN
        ltStart := LTIME();
        fbClock.Tick();
        HandleKeys();
        GVL_Doom.fbEngine.NextStep();
        IF pLink^.nState = 5 THEN
            fbScreen.Count();
            GVL_Doom.fbEngine.Counted();
        END_IF
        ltUsed := LTIME() - ltStart;
        rStepMs := LINT_TO_REAL(LTIME_TO_LINT(ltUsed)) / 1000000.0;
        rStepMaxMs := MAX(rStepMaxMs, rStepMs);
    END_IF
ELSIF pLink^.nState = 3 THEN
    // The step is done, now its picture
    Picture();
ELSIF pLink^.nState = 4 THEN
    diResult := -2;
    sError := GVL_Doom.sError;
END_IF
''', None),
("method", "HandleKeys", '''// ---- the menus and the map get the keys first, the game gets the rest
METHOD PRIVATE HandleKeys
VAR
    nUse : DINT;
    nAt : DINT;
END_VAR
''', '''WHILE pLink^.nKeysIn - pLink^.nKeysOut < 32 DO
    IF NOT fbClock.NextKey() THEN
        EXIT;
    END_IF
    nUse := fbScreen.Key(fbClock.nKey, fbClock.xDown, fbClock.nTyped);
    IF nUse > 0 THEN
        IF NOT fbClock.xDown THEN
            nUse := 0;
        END_IF
        nAt := pLink^.nKeysIn MOD 32;
        pLink^.arKeyCode[nAt] := DINT_TO_BYTE(fbClock.nKey);
        pLink^.arKeyTyped[nAt] := DINT_TO_BYTE(fbClock.nTyped);
        pLink^.arKeyDown[nAt] := DINT_TO_BYTE(nUse);
        pLink^.nKeysIn := pLink^.nKeysIn + 1;
    END_IF
    IF pLink^.nCommand <> 0 THEN
        GVL_Doom.fbEngine.TakeOver(); // first let the game do this
    END_IF
END_WHILE
''', None),
("method", "Picture", '''// ---- draw one picture. The melt takes about 30 clock steps, the game waits
METHOD PRIVATE Picture
VAR
    ltStart : LTIME;
    ltUsed : LTIME;
    xDone : BOOL;
END_VAR
''', '''ltStart := LTIME();
IF fbScreen.xMelting THEN
    IF NOT fbClock.xDue THEN
        RETURN;
    END_IF
    fbClock.Tick();
    fbScreen.Melt();
    xDone := TRUE;
ELSIF NOT fbScreen.Resize() THEN
    fbScreen.Draw();
    xDone := NOT fbScreen.xMelting;
END_IF
IF xDone THEN
    fbScreen.Show();
    IF NOT fbScreen.xMelting THEN
        GVL_Doom.fbEngine.Drawn();
    END_IF
END_IF

ltUsed := LTIME() - ltStart;
rRenderMs := LINT_TO_REAL(LTIME_TO_LINT(ltUsed)) / 1000000.0;
rAverageMs := rAverageMs + (rRenderMs - rAverageMs) * 0.02;
IF xResetMax THEN
    xResetMax := FALSE;
    rMaxMs := 0.0;
    rStepMaxMs := 0.0;
END_IF
IF rRenderMs > rMaxMs THEN
    rMaxMs := rRenderMs;
END_IF
''', None),
("fb", "FB_DoomOpl", '''// The Yamaha YM3812 (OPL2), the music chip of the 1993 sound cards, without
// its rhythm mode, because DOOM does not use that.
// Follows the Nuked OPL3 emulator 1.8, Copyright (C) 2013-2020 Nuke.YKT
// (LGPL version 2.1 or later).
// WriteRegister sets a register, like DOOM did. Every call of the block gives
// the next nSamples samples. The chip makes 49716 samples per second.
FUNCTION_BLOCK FB_DoomOpl
VAR_INPUT
    nSamples : DINT; // 1..64
END_VAR
VAR_OUTPUT
    ariOut : ARRAY[0..63] OF INT;
END_VAR
VAR
    arOperators : ARRAY[0..17] OF ST_OplOperator; // channel c has 2 * c and 2 * c + 1
    arChannels : ARRAY[0..8] OF ST_OplChannel;
    xReady : BOOL;
    ariWaves : ARRAY[0..4095] OF INT; // 4 waves of 1024 steps as a logarithm, + 16384 = below zero
    ariLoudness : ARRAY[0..8191] OF INT; // from logarithm to sample
    nDone : DINT;
    nCount : DINT;
    arnMix : ARRAY[0..63] OF DINT;
    arnBend : ARRAY[0..63] OF DINT; // the output of a first operator
    c : DINT;
    i : DINT;
    // The clocks of the chip
    nClock : DINT; // samples, 0..1023
    nTremoloStep : DINT; // 0..209
    nVibratoStep : DINT; // 0..7
    nTremolo : DINT;
    xFadeClock : BOOL; // ticks every second sample
    dwFadeTimer : DWORD;
    nFadeAdd : DINT;
    nFadeStep : DINT;
    arxTick : ARRAY[0..63] OF BOOL; // these three for every sample of a piece
    arnAdd : ARRAY[0..63] OF DINT;
    arnStep : ARRAY[0..63] OF DINT;
END_VAR
VAR CONSTANT
    SILENT : DINT := 511;
    arnMultiply : ARRAY[0..15] OF DINT := [1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 20, 24, 24, 30, 30]; // in halves
    arnHighNotes : ARRAY[0..15] OF DINT := [0, 32, 40, 45, 48, 51, 53, 55, 56, 58, 59, 60, 61, 62, 63, 64];
    arnFadeSteps : ARRAY[0..15] OF DINT := [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 1, 1, 1, 0];
END_VAR
''', '''IF NOT xReady THEN
    MakeTables();
    xReady := TRUE;
END_IF

nDone := 0;
WHILE nDone < nSamples DO
    // In pieces, so that the vibrato and the tremolo do not change within a piece
    nCount := MIN(nSamples - nDone, 64 - nClock MOD 64);
    MakeClocks();
    FOR i := 0 TO nCount - 1 DO
        arnMix[i] := 0;
    END_FOR
    FOR c := 0 TO 8 DO
        IF arChannels[c].xAdd THEN
            Generate(2 * c, TRUE, FALSE, TRUE);
            Generate(2 * c + 1, FALSE, FALSE, TRUE);
        ELSE
            Generate(2 * c, TRUE, FALSE, FALSE);
            Generate(2 * c + 1, FALSE, TRUE, TRUE);
        END_IF
    END_FOR
    FOR i := 0 TO nCount - 1 DO
        ariOut[nDone + i] := DINT_TO_INT(LIMIT(-32768, arnMix[i], 32767));
    END_FOR
    nDone := nDone + nCount;

    nClock := nClock + nCount;
    IF nClock MOD 64 = 0 THEN
        nTremoloStep := (nTremoloStep + 1) MOD 210;
        nTremolo := MIN(nTremoloStep, 210 - nTremoloStep) / 16;
    END_IF
    IF nClock = 1024 THEN
        nClock := 0;
        nVibratoStep := (nVibratoStep + 1) MOD 8;
    END_IF
END_WHILE
''', None),
("method", "MakeTables", '''// ---- the two tables that are fixed in the real chip, and the silent start
METHOD PRIVATE MakeTables
VAR
    j : DINT;
    nPart : DINT;
    nValue : DINT;
    rValue : LREAL;
END_VAR
''', '''FOR j := 0 TO 1023 DO
    // A quarter of a sine as a logarithm, up in the first quarter, down in the second
    nPart := j MOD 256;
    IF (j / 256) MOD 2 = 1 THEN
        nPart := 255 - nPart;
    END_IF
    rValue := SIN((DINT_TO_LREAL(nPart) + 0.5) * 3.14159265358979 / 512.0);
    nValue := LREAL_TO_DINT(-256.0 * LN(rValue) / LN(2.0));
    ariWaves[j] := DINT_TO_INT(nValue);
    ariWaves[1024 + j] := DINT_TO_INT(nValue);
    ariWaves[2048 + j] := DINT_TO_INT(nValue);
    ariWaves[3072 + j] := DINT_TO_INT(nValue);
    IF j >= 512 THEN
        ariWaves[j] := DINT_TO_INT(nValue + 16384);
        ariWaves[1024 + j] := 4096;
    END_IF
    IF (j / 256) MOD 2 = 1 THEN
        ariWaves[3072 + j] := 4096;
    END_IF
END_FOR
FOR j := 0 TO 8191 DO
    rValue := EXPT(2.0, DINT_TO_LREAL(255 - j MOD 256) / 256.0);
    nValue := LREAL_TO_DINT((rValue - 1.0) * 1024.0) * 2 + 2048;
    ariLoudness[j] := DWORD_TO_INT(SHR(DINT_TO_DWORD(nValue), j / 256));
END_FOR
FOR j := 0 TO 17 DO
    arOperators[j].nStage := 3;
    arOperators[j].nFade := SILENT;
END_FOR
''', None),
("method", "MakeClocks", '''// ---- the clock of the fading, for every sample of this piece
METHOD PRIVATE MakeClocks
VAR
    j : DINT;
    dwBits : DWORD;
END_VAR
''', '''FOR j := 0 TO nCount - 1 DO
    arxTick[j] := xFadeClock;
    arnAdd[j] := nFadeAdd;
    arnStep[j] := nFadeStep;
    IF xFadeClock THEN
        // How many zeros are at the end of the timer?
        dwBits := dwFadeTimer AND 16#1FFF;
        nFadeAdd := 0;
        IF dwBits <> 0 THEN
            nFadeAdd := 1;
            WHILE (dwBits AND 1) = 0 DO
                dwBits := SHR(dwBits, 1);
                nFadeAdd := nFadeAdd + 1;
            END_WHILE
        END_IF
        nFadeStep := DWORD_TO_DINT(dwFadeTimer AND 3);
        dwFadeTimer := (dwFadeTimer + 1) AND 16#1FFF;
    END_IF
    xFadeClock := NOT xFadeClock;
END_FOR
''', None),
("method", "Generate", '''// ---- one operator, for all samples of this piece
METHOD PRIVATE Generate
VAR_INPUT
    nOperator : DINT;
    xFirst : BOOL; // the first of the two: with feedback
    xBend : BOOL; // bent by the first one
    xAudible : BOOL; // goes to the output
END_VAR
VAR
    pOp : POINTER TO ST_OplOperator;
    pChannel : POINTER TO ST_OplChannel;
    j : DINT;
    xKey : BOOL;
    xReset : BOOL;
    xSteady : BOOL;
    nStage : DINT;
    nFade : DINT;
    nFadeNew : DINT;
    dwPhase : DWORD;
    dwSpeed : DWORD;
    nOut : DINT;
    nOutBefore : DINT;
    nBase : DINT;
    nFrequency : DINT;
    nHigh : DINT;
    nBendBy : DINT;
    nFeedback : DINT;
    nValue : DINT;
    nShift : DINT;
    nRate : DINT;
    nRateHigh : DINT;
    nRateLow : DINT;
    nSustain : DINT;
    arnRates : ARRAY[0..3] OF DINT;
END_VAR
''', '''pOp := ADR(arOperators[nOperator]);
pChannel := ADR(arChannels[nOperator / 2]);
xKey := pChannel^.xKey;
nStage := pOp^.nStage;
nFade := pOp^.nFade;

// How soft: the volume, softer for high notes, and the tremolo
nFrequency := pChannel^.nFrequency;
nHigh := MAX(0, arnHighNotes[nFrequency / 64] * 4 - (8 - pChannel^.nOctave) * 32);
nBase := pOp^.nSofter * 4;
IF pOp^.nHighSofter = 1 THEN
    nBase := nBase + nHigh / 2;
ELSIF pOp^.nHighSofter = 2 THEN
    nBase := nBase + nHigh / 4;
ELSIF pOp^.nHighSofter = 3 THEN
    nBase := nBase + nHigh;
END_IF
IF pOp^.xTremolo THEN
    nBase := nBase + nTremolo;
END_IF

// How fast it fades in every stage. 0 = not at all
nHigh := pChannel^.nOctave * 2 + nFrequency / 256 MOD 2;
arnRates[0] := pOp^.nAttack;
arnRates[1] := pOp^.nDecay;
arnRates[2] := pOp^.nRelease;
arnRates[3] := pOp^.nRelease;
IF pOp^.xHold THEN
    arnRates[2] := 0;
END_IF
IF NOT pOp^.xFastHigh THEN
    nHigh := nHigh / 4;
END_IF
FOR j := 0 TO 3 DO
    IF arnRates[j] > 0 THEN
        nRate := arnRates[j] * 4 + nHigh;
        IF nRate >= 64 THEN
            nRate := 60 + nRate MOD 4;
        END_IF
        arnRates[j] := nRate;
    END_IF
END_FOR
nSustain := pOp^.nSustain;

// The speed through the wave: the note, with vibrato
IF pOp^.xVibrato THEN
    nValue := nFrequency / 128;
    IF nVibratoStep MOD 4 = 0 THEN
        nValue := 0;
    ELSIF nVibratoStep MOD 2 = 1 THEN
        nValue := nValue / 2;
    END_IF
    nValue := nValue / 2;
    IF nVibratoStep >= 4 THEN
        nFrequency := nFrequency - nValue;
    ELSE
        nFrequency := nFrequency + nValue;
    END_IF
END_IF
nValue := DWORD_TO_DINT(SHL(DINT_TO_DWORD(nFrequency), pChannel^.nOctave)) / 2;
dwSpeed := DINT_TO_DWORD(nValue * arnMultiply[pOp^.nMultiply] / 2);

dwPhase := pOp^.dwPhase;
nOut := pOp^.nOut;
nOutBefore := pOp^.nOutBefore;
nFeedback := 0;
IF xFirst THEN
    nFeedback := pChannel^.nFeedback;
END_IF
nBendBy := 0;

FOR j := 0 TO nCount - 1 DO
    IF nFeedback > 0 THEN
        // + 1048576 is a whole number of waves, so that it is never below zero
        nBendBy := DWORD_TO_DINT(SHR(DINT_TO_DWORD(nOut + nOutBefore + 1048576), 9 - nFeedback));
    ELSIF xBend THEN
        nBendBy := arnBend[j] + 1048576;
    END_IF
    nOutBefore := nOut;
    nValue := nBase + nFade;

    // The fading: what changes for the next sample
    xReset := FALSE;
    IF xKey THEN
        xSteady := (nStage = 2) AND (arnRates[2] = 0) AND (nFade < 504);
    ELSE
        xSteady := (nStage = 3) AND (nFade = SILENT);
    END_IF
    IF NOT xSteady THEN
        xReset := xKey AND (nStage = 3);
        IF xReset THEN
            nRate := arnRates[0];
        ELSE
            nRate := arnRates[nStage];
        END_IF
        nRateHigh := nRate / 4;
        nRateLow := nRate MOD 4;
        nShift := 0;
        IF nRate = 0 THEN
            nShift := 0;
        ELSIF nRateHigh < 12 THEN
            IF arxTick[j] THEN
                CASE nRateHigh + arnAdd[j] OF
                    12:
                        nShift := 1;
                    13:
                        nShift := nRateLow / 2;
                    14:
                        nShift := nRateLow MOD 2;
                END_CASE
            END_IF
        ELSE
            nShift := MIN(3, nRateHigh - 12 + arnFadeSteps[nRateLow * 4 + arnStep[j]]);
            IF (nShift = 0) AND arxTick[j] THEN
                nShift := 1;
            END_IF
        END_IF

        nFadeNew := nFade;
        IF xReset THEN
            IF nRateHigh = 15 THEN
                nFadeNew := 0;
            END_IF
            nStage := 0;
        ELSIF nStage = 0 THEN
            IF nFade = 0 THEN
                nStage := 1;
            ELSIF xKey AND (nShift > 0) AND (nRateHigh <> 15) THEN
                nFadeNew := nFade - 1 - DWORD_TO_DINT(SHR(DINT_TO_DWORD(nFade), 4 - nShift));
            END_IF
        ELSIF nFade >= 504 THEN
            nFadeNew := SILENT;
            IF (nStage = 1) AND (nSustain = 31) THEN
                nStage := 2;
            END_IF
        ELSIF (nStage = 1) AND (nFade / 16 = nSustain) THEN
            nStage := 2;
        ELSIF nShift > 0 THEN
            nFadeNew := nFade + DWORD_TO_DINT(SHL(DWORD#1, nShift - 1));
        END_IF
        nFade := nFadeNew;
        IF NOT xKey THEN
            nStage := 3;
        END_IF
    END_IF

    // The sample: a place in the wave, made softer
    nOut := ariWaves[pOp^.nWave * 1024 + DWORD_TO_DINT((SHR(dwPhase, 9) + DINT_TO_DWORD(nBendBy)) AND 1023)];
    IF xReset THEN
        dwPhase := 0;
    END_IF
    dwPhase := dwPhase + dwSpeed;
    IF nOut >= 16384 THEN
        nOut := -1 - ariLoudness[MIN(8191, nOut - 16384 + nValue * 8)];
    ELSE
        nOut := ariLoudness[MIN(8191, nOut + nValue * 8)];
    END_IF
    IF xAudible THEN
        arnMix[j] := arnMix[j] + nOut;
    ELSE
        arnBend[j] := nOut;
    END_IF
END_FOR

pOp^.nStage := nStage;
pOp^.nFade := nFade;
pOp^.dwPhase := dwPhase;
pOp^.nOut := nOut;
pOp^.nOutBefore := nOutBefore;
''', None),
("method", "WriteRegister", '''// ---- set one of the registers of the chip
METHOD WriteRegister
VAR_INPUT
    nRegister : DINT;
    nValue : DINT; // 0..255
END_VAR
VAR
    nGroup : DINT;
    nPlace : DINT;
    nOp : DINT;
END_VAR
''', '''nGroup := nRegister / 32;
nPlace := nRegister MOD 32;
IF (nGroup = 5) OR (nGroup = 6) THEN
    // 16#A0, 16#B0 and 16#C0 are for a channel
    IF nPlace MOD 16 > 8 THEN
        RETURN;
    END_IF
    IF nRegister < 16#B0 THEN
        arChannels[nPlace].nFrequency := arChannels[nPlace].nFrequency / 256 * 256 + nValue;
    ELSIF nRegister < 16#C0 THEN
        nPlace := nPlace - 16;
        arChannels[nPlace].nFrequency := arChannels[nPlace].nFrequency MOD 256 + nValue MOD 4 * 256;
        arChannels[nPlace].nOctave := nValue / 4 MOD 8;
        arChannels[nPlace].xKey := nValue / 32 MOD 2 = 1;
    ELSIF nRegister < 16#D0 THEN
        arChannels[nPlace].nFeedback := nValue / 2 MOD 8;
        arChannels[nPlace].xAdd := nValue MOD 2 = 1;
    END_IF
    RETURN;
END_IF

// The others are for an operator. They lie in 3 rows of 8, of which 6 are used
IF (nPlace > 21) OR (nPlace MOD 8 > 5) THEN
    RETURN;
END_IF
nOp := (nPlace / 8 * 3 + nPlace MOD 8 MOD 3) * 2 + nPlace MOD 8 / 3;
CASE nGroup OF
    1:
        arOperators[nOp].xTremolo := nValue / 128 MOD 2 = 1;
        arOperators[nOp].xVibrato := nValue / 64 MOD 2 = 1;
        arOperators[nOp].xHold := nValue / 32 MOD 2 = 1;
        arOperators[nOp].xFastHigh := nValue / 16 MOD 2 = 1;
        arOperators[nOp].nMultiply := nValue MOD 16;
    2:
        arOperators[nOp].nHighSofter := nValue / 64;
        arOperators[nOp].nSofter := nValue MOD 64;
    3:
        arOperators[nOp].nAttack := nValue / 16;
        arOperators[nOp].nDecay := nValue MOD 16;
    4:
        arOperators[nOp].nSustain := nValue / 16;
        IF nValue >= 240 THEN
            arOperators[nOp].nSustain := 31;
        END_IF
        arOperators[nOp].nRelease := nValue MOD 16;
    7:
        arOperators[nOp].nWave := nValue MOD 4;
END_CASE
''', None),
("fb", "FB_DoomOplCard", '''// The AdLib or Sound Blaster of 1993: plays the notes of a song on the Yamaha chip.
// Every call gives the next nSamples samples. Another music card needs the
// same methods, those that are not private, and FB_DoomSong tells it the same.
// Follows i_oplmusic.c of Chocolate Doom, Copyright (C) 1993-1996 id Software,
// Copyright (C) 2005-2014 Simon Howard (GPL version 2 or later): it does what
// the music driver of DOOM 1.9 did.
FUNCTION_BLOCK FB_DoomOplCard
VAR_INPUT
    nSamples : DINT; // 1..64
    pInstruments : POINTER TO BYTE; // the lump GENMIDI: 8 letters, then 175 x 36 bytes
END_VAR
VAR_OUTPUT
    ariOut : ARRAY[0..63] OF INT;
END_VAR
VAR
    fbOpl : FB_DoomOpl;
    nMenuVolume : DINT; // the setting of the menu, 0..127
    nStartVolume : DINT; // the same, when the song started
    arTracks : ARRAY[0..15] OF ST_OplTrack;
    // The 9 channels of the chip. The longest waiting one is the first in its list
    arVoices : ARRAY[0..8] OF ST_OplVoice;
    arnFree : ARRAY[0..8] OF DINT;
    nFree : DINT;
    arnUsed : ARRAY[0..8] OF DINT;
    nUsed : DINT;
END_VAR
VAR CONSTANT
    DRUMS : DINT := 15; // the track with the drums
    ariTones : ARRAY[0..667] OF INT := [
        307, 307, 308, 308, 309, 310, 310, 311, 311, 312, 312, 313, 313, 314, 315, 315,
        316, 316, 317, 317, 318, 319, 319, 320, 320, 321, 322, 322, 323, 323, 324, 324,
        325, 326, 326, 327, 327, 328, 329, 329, 330, 330, 331, 332, 332, 333, 333, 334,
        335, 335, 336, 336, 337, 338, 338, 339, 339, 340, 341, 341, 342, 343, 343, 344,
        344, 345, 346, 346, 347, 347, 348, 349, 349, 350, 351, 351, 352, 353, 353, 354,
        354, 355, 356, 356, 357, 358, 358, 359, 360, 360, 361, 362, 362, 363, 364, 364,
        365, 366, 366, 367, 368, 368, 369, 370, 370, 371, 372, 372, 373, 374, 374, 375,
        376, 376, 377, 378, 378, 379, 380, 380, 381, 382, 382, 383, 384, 385, 385, 386,
        387, 387, 388, 389, 389, 390, 391, 392, 392, 393, 394, 394, 395, 396, 397, 397,
        398, 399, 399, 400, 401, 402, 402, 403, 404, 404, 405, 406, 407, 407, 408, 409,
        410, 410, 411, 412, 413, 413, 414, 415, 416, 416, 417, 418, 419, 419, 420, 421,
        422, 422, 423, 424, 425, 425, 426, 427, 428, 429, 429, 430, 431, 432, 432, 433,
        434, 435, 436, 436, 437, 438, 439, 440, 440, 441, 442, 443, 444, 444, 445, 446,
        447, 448, 448, 449, 450, 451, 452, 452, 453, 454, 455, 456, 457, 457, 458, 459,
        460, 461, 462, 462, 463, 464, 465, 466, 467, 467, 468, 469, 470, 471, 472, 472,
        473, 474, 475, 476, 477, 478, 478, 479, 480, 481, 482, 483, 484, 485, 485, 486,
        487, 488, 489, 490, 491, 492, 493, 493, 494, 495, 496, 497, 498, 499, 500, 501,
        502, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 513, 514, 515,
        516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 528, 529, 530,
        531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546,
        547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562,
        563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578,
        580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595,
        596, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 610, 611, 612, 613,
        614, 615, 616, 617, 618, 620, 621, 622, 623, 624, 625, 626, 627, 629, 630, 631,
        632, 633, 634, 635, 637, 638, 639, 640, 641, 642, 644, 645, 646, 647, 648, 649,
        651, 652, 653, 654, 655, 656, 658, 659, 660, 661, 662, 664, 665, 666, 667, 668,
        670, 671, 672, 673, 674, 676, 677, 678, 679, 681, 682, 683, 684, 686, 687, 688,
        689, 690, 692, 693, 694, 695, 697, 698, 699, 701, 702, 703, 704, 706, 707, 708,
        709, 711, 712, 713, 715, 716, 717, 718, 720, 721, 722, 724, 725, 726, 728, 729,
        730, 732, 733, 734, 736, 737, 738, 740, 741, 742, 744, 745, 746, 748, 749, 750,
        752, 753, 754, 756, 757, 758, 760, 761, 763, 764, 765, 767, 768, 770, 771, 772,
        774, 775, 777, 778, 779, 781, 782, 784, 785, 786, 788, 789, 791, 792, 794, 795,
        796, 798, 799, 801, 802, 804, 805, 807, 808, 809, 811, 812, 814, 815, 817, 818,
        820, 821, 823, 824, 826, 827, 829, 830, 832, 833, 835, 836, 838, 839, 841, 842,
        844, 845, 847, 848, 850, 851, 853, 855, 856, 858, 859, 861, 862, 864, 865, 867,
        869, 870, 872, 873, 875, 876, 878, 880, 881, 883, 884, 886, 888, 889, 891, 892,
        894, 896, 897, 899, 900, 902, 904, 905, 907, 909, 910, 912, 914, 915, 917, 919,
        920, 922, 924, 925, 927, 929, 930, 932, 934, 935, 937, 939, 940, 942, 944, 945,
        947, 949, 951, 952, 954, 956, 957, 959, 961, 963, 964, 966, 968, 970, 971, 973,
        975, 977, 978, 980, 982, 984, 986, 987, 989, 991, 993, 995, 996, 998, 1000, 1002,
        1004, 1005, 1007, 1009, 1011, 1013, 1014, 1016, 1018, 1020, 1022, 876];
    ariVolumes : ARRAY[0..127] OF INT := [
        0, 1, 3, 5, 6, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22, 23,
        25, 26, 27, 29, 30, 32, 33, 34, 36, 37, 39, 41, 43, 45, 47, 49,
        50, 52, 54, 55, 57, 59, 60, 61, 63, 64, 66, 67, 68, 69, 71, 72,
        73, 74, 75, 76, 77, 79, 80, 81, 82, 83, 84, 84, 85, 86, 87, 88,
        89, 90, 91, 92, 92, 93, 94, 95, 96, 96, 97, 98, 99, 99, 100, 101,
        101, 102, 103, 103, 104, 105, 105, 106, 107, 107, 108, 109, 109, 110, 110, 111,
        112, 112, 113, 113, 114, 114, 115, 115, 116, 117, 117, 118, 118, 119, 119, 120,
        120, 121, 121, 122, 122, 123, 123, 123, 124, 124, 125, 125, 126, 126, 127, 127];
END_VAR
''', '''fbOpl.nSamples := nSamples;
fbOpl();
ariOut := fbOpl.ariOut;
''', None),
("method", "Start", '''// ---- all voices are free, and silent
METHOD Start
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 8 DO
    arVoices[j].nTrack := -1;
    arVoices[j].nInstrument := -1;
    arnFree[j] := j;
END_FOR
nFree := 9;
nUsed := 0;
FOR j := 16#40 TO 16#55 DO
    fbOpl.WriteRegister(j, 16#3F);
END_FOR
''', None),
("method", "StartSong", '''// ---- a new song, or the same one again
METHOD StartSong
VAR
    j : DINT;
END_VAR
''', '''nStartVolume := nMenuVolume;
FOR j := 0 TO 15 DO
    arTracks[j].nInstrument := 0;
    arTracks[j].nWanted := 100;
    arTracks[j].nVolume := MIN(100, nMenuVolume);
    arTracks[j].nBend := 0;
    arTracks[j].nLoudness := 127;
END_FOR
''', None),
("method", "StopSong", '''// ---- all keys up
METHOD StopSong
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 15 DO
    ReleaseKey(j, -1);
END_FOR
''', None),
("method", "Pause", '''// ---- like in DOOM: the notes stop, the drums fade out by themselves
METHOD Pause
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 8 DO
    IF (arVoices[j].nTrack >= 0) AND (arVoices[j].nInstrument < 128) THEN
        fbOpl.WriteRegister(16#B0 + j, arVoices[j].nTone / 256);
    END_IF
END_FOR
''', None),
("method", "SetMenuVolume", '''// ---- the setting of the menu
METHOD SetMenuVolume
VAR_INPUT
    nVolume : DINT; // 0..127
END_VAR
VAR
    j : DINT;
END_VAR
''', '''IF nVolume = nMenuVolume THEN
    RETURN;
END_IF
nMenuVolume := nVolume;
FOR j := 0 TO 14 DO
    ChangeVolume(j, arTracks[j].nWanted, FALSE);
END_FOR
ChangeVolume(DRUMS, nVolume, FALSE);
''', None),
("method", "SetTrackInstrument", '''METHOD SetTrackInstrument
VAR_INPUT
    nTrack : DINT;
    nInstrument : DINT;
END_VAR
''', '''arTracks[nTrack].nInstrument := nInstrument;
''', None),
("method", "SetTrackVolume", '''// ---- the song changes the volume of a track
METHOD SetTrackVolume
VAR_INPUT
    nTrack : DINT;
    nVolume : DINT;
END_VAR
''', '''ChangeVolume(nTrack, nVolume, TRUE);
''', None),
("method", "ChangeVolume", '''// ---- never louder than the menu. And what the song asks for is also never
// louder than the menu was when the song started: the music driver of DOOM did that
METHOD PRIVATE ChangeVolume
VAR_INPUT
    nTrack : DINT;
    nVolume : DINT;
    xSong : BOOL;
END_VAR
VAR
    j : DINT;
END_VAR
''', '''arTracks[nTrack].nWanted := nVolume;
arTracks[nTrack].nVolume := MIN(nVolume, nMenuVolume);
IF xSong THEN
    arTracks[nTrack].nVolume := MIN(arTracks[nTrack].nVolume, nStartVolume);
END_IF
FOR j := 0 TO 8 DO
    IF arVoices[j].nTrack = nTrack THEN
        SetVolume(j);
    END_IF
END_FOR
''', None),
("method", "ReleaseKey", '''// ---- a key goes up. -1 = all keys of this track
METHOD ReleaseKey
VAR_INPUT
    nTrack : DINT;
    nKey : DINT;
END_VAR
VAR
    j : DINT;
END_VAR
''', '''j := 0;
WHILE j < nUsed DO
    IF (arVoices[arnUsed[j]].nTrack = nTrack) AND ((arVoices[arnUsed[j]].nKey = nKey) OR (nKey < 0)) THEN
        FreeVoice(j);
    ELSE
        j := j + 1;
    END_IF
END_WHILE
''', None),
("method", "PressKey", '''// ---- a key goes down. Loudness -1 = the same as the key before on this track
METHOD PressKey
VAR_INPUT
    nTrack : DINT;
    nKey : DINT;
    nLoudness : DINT;
END_VAR
VAR
    nInstrument : DINT;
    nNote : DINT;
    nLeast : DINT;
    j : DINT;
END_VAR
''', '''IF nLoudness >= 0 THEN
    arTracks[nTrack].nLoudness := nLoudness;
END_IF
IF arTracks[nTrack].nLoudness = 0 THEN
    ReleaseKey(nTrack, nKey);
    RETURN;
END_IF
nInstrument := arTracks[nTrack].nInstrument;
nNote := nKey;
IF nTrack = DRUMS THEN
    // Every key is another drum, they come behind the 128 instruments
    IF (nKey < 35) OR (nKey > 81) THEN
        RETURN;
    END_IF
    nInstrument := 128 + nKey - 35;
    nNote := 60;
END_IF

IF nFree = 0 THEN
    // All 9 are in use: stop the second voice of an instrument, or else the highest track
    nLeast := 0;
    FOR j := 0 TO nUsed - 1 DO
        IF (arVoices[arnUsed[j]].nPart = 1) OR (arVoices[arnUsed[j]].nTrack >= arVoices[arnUsed[nLeast]].nTrack) THEN
            nLeast := j;
        END_IF
    END_FOR
    FreeVoice(nLeast);
END_IF
StartVoice(nTrack, nInstrument, 0, nNote, nKey);
IF Setting(nInstrument, 0) / 4 MOD 2 = 1 THEN
    StartVoice(nTrack, nInstrument, 1, nNote, nKey);
END_IF
''', None),
("method", "BendTrack", '''// ---- the pitch wheel
METHOD BendTrack
VAR_INPUT
    nTrack : DINT;
    nBend : DINT;
END_VAR
VAR
    arnBent : ARRAY[0..8] OF DINT;
    nBent : DINT;
    nOther : DINT;
    j : DINT;
END_VAR
''', '''arTracks[nTrack].nBend := nBend;
// Like in DOOM, the voices of this track move to the end of the list
FOR j := 0 TO nUsed - 1 DO
    IF arVoices[arnUsed[j]].nTrack = nTrack THEN
        SetTone(arnUsed[j]);
        arnBent[nBent] := arnUsed[j];
        nBent := nBent + 1;
    ELSE
        arnUsed[nOther] := arnUsed[j];
        nOther := nOther + 1;
    END_IF
END_FOR
FOR j := 0 TO nBent - 1 DO
    arnUsed[nOther + j] := arnBent[j];
END_FOR
''', None),
("method", "FreeVoice", '''// ---- key up: the voice fades out, and may be used again
METHOD PRIVATE FreeVoice
VAR_INPUT
    nPlace : DINT; // in arnUsed
END_VAR
VAR
    v : DINT;
    j : DINT;
END_VAR
''', '''v := arnUsed[nPlace];
fbOpl.WriteRegister(16#B0 + v, arVoices[v].nTone / 256);
arVoices[v].nTrack := -1;
nUsed := nUsed - 1;
FOR j := nPlace TO nUsed - 1 DO
    arnUsed[j] := arnUsed[j + 1];
END_FOR
arnFree[nFree] := v;
nFree := nFree + 1;
''', None),
("method", "StartVoice", '''// ---- play a note on the voice that is free the longest
METHOD PRIVATE StartVoice
VAR_INPUT
    nTrack : DINT;
    nInstrument : DINT;
    nPart : DINT;
    nNote : DINT;
    nKey : DINT;
END_VAR
VAR
    v : DINT;
    j : DINT;
END_VAR
''', '''IF nFree = 0 THEN
    RETURN;
END_IF
v := arnFree[0];
nFree := nFree - 1;
FOR j := 0 TO nFree - 1 DO
    arnFree[j] := arnFree[j + 1];
END_FOR
arnUsed[nUsed] := v;
nUsed := nUsed + 1;

arVoices[v].nTrack := nTrack;
arVoices[v].nKey := nKey;
arVoices[v].nNote := nNote;
IF Setting(nInstrument, 0) MOD 2 = 1 THEN
    arVoices[v].nNote := Setting(nInstrument, 3); // always the same note
END_IF
arVoices[v].nLoudness := arTracks[nTrack].nLoudness;
SetInstrument(v, nInstrument, nPart);
SetVolume(v);
arVoices[v].nTone := 0;
SetTone(v);
''', None),
("method", "Setting", '''// ---- a byte of an instrument
METHOD PRIVATE Setting : DINT
VAR_INPUT
    nInstrument : DINT;
    nByte : DINT;
END_VAR
''', '''Setting := BYTE_TO_DINT(pInstruments[8 + nInstrument * 36 + nByte]);
''', "DINT"),
("method", "SetInstrument", '''// ---- 16 bytes: 6 for the first operator, 1 for the two together, 6 for the
// second operator, 1 unused, 2 to shift the note
METHOD PRIVATE SetInstrument
VAR_INPUT
    v : DINT;
    nInstrument : DINT;
    nPart : DINT;
END_VAR
VAR
    nFrom : DINT;
    nOp : DINT;
END_VAR
''', '''IF (arVoices[v].nInstrument = nInstrument) AND (arVoices[v].nPart = nPart) THEN
    RETURN;
END_IF
arVoices[v].nInstrument := nInstrument;
arVoices[v].nPart := nPart;
nFrom := 4 + nPart * 16;
nOp := v / 3 * 8 + v MOD 3;

// Silent until SetVolume. If the first operator only bends the second, it has a fixed volume
arVoices[v].nVolume2 := Setting(nInstrument, nFrom + 11) / 64 * 64 + 63;
arVoices[v].nVolume1 := Setting(nInstrument, nFrom + 4) / 64 * 64 + 63;
IF Setting(nInstrument, nFrom + 6) MOD 2 = 0 THEN
    arVoices[v].nVolume1 := Setting(nInstrument, nFrom + 4) / 64 * 64 + Setting(nInstrument, nFrom + 5) MOD 64;
END_IF
SetOperator(nOp + 3, nInstrument, nFrom + 7, arVoices[v].nVolume2);
SetOperator(nOp, nInstrument, nFrom, arVoices[v].nVolume1);
fbOpl.WriteRegister(16#C0 + v, Setting(nInstrument, nFrom + 6));
''', None),
("method", "SetOperator", '''METHOD PRIVATE SetOperator
VAR_INPUT
    nOp : DINT;
    nInstrument : DINT;
    nFrom : DINT;
    nVolume : DINT;
END_VAR
''', '''fbOpl.WriteRegister(16#40 + nOp, nVolume);
fbOpl.WriteRegister(16#20 + nOp, Setting(nInstrument, nFrom));
fbOpl.WriteRegister(16#60 + nOp, Setting(nInstrument, nFrom + 1));
fbOpl.WriteRegister(16#80 + nOp, Setting(nInstrument, nFrom + 2));
fbOpl.WriteRegister(16#E0 + nOp, Setting(nInstrument, nFrom + 3));
''', None),
("method", "SetVolume", '''// ---- the volume of the key and of the track together. 0 = loudest, 63 = silent
METHOD PRIVATE SetVolume
VAR_INPUT
    v : DINT;
END_VAR
VAR
    nSofter : DINT;
    nFirst : DINT;
    nFrom : DINT;
    nOp : DINT;
END_VAR
''', '''nSofter := INT_TO_DINT(ariVolumes[arVoices[v].nLoudness]) * (INT_TO_DINT(ariVolumes[arTracks[arVoices[v].nTrack].nVolume]) + 1);
nSofter := 63 - nSofter / 256;
IF nSofter = arVoices[v].nVolume2 MOD 64 THEN
    RETURN;
END_IF
nOp := v / 3 * 8 + v MOD 3;
arVoices[v].nVolume2 := arVoices[v].nVolume2 / 64 * 64 + nSofter;
fbOpl.WriteRegister(16#43 + nOp, arVoices[v].nVolume2);

// Two operators that are added both need the volume
nFrom := 4 + arVoices[v].nPart * 16;
nFirst := Setting(arVoices[v].nInstrument, nFrom + 5);
IF (Setting(arVoices[v].nInstrument, nFrom + 6) MOD 2 = 1) AND (nFirst <> 63) THEN
    nFirst := MAX(nFirst, nSofter) + arVoices[v].nVolume1 / 64 * 64;
    IF nFirst <> arVoices[v].nVolume1 THEN
        arVoices[v].nVolume1 := nFirst;
        fbOpl.WriteRegister(16#40 + nOp, nFirst);
    END_IF
END_IF
''', None),
("method", "SetTone", '''// ---- the frequency of the note, and key down
METHOD PRIVATE SetTone
VAR_INPUT
    v : DINT;
END_VAR
VAR
    nInstrument : DINT;
    nPart : DINT;
    nNote : DINT;
    nPlace : DINT;
    nTone : DINT;
END_VAR
''', '''nInstrument := arVoices[v].nInstrument;
nPart := arVoices[v].nPart;
nNote := arVoices[v].nNote;
IF Setting(nInstrument, 0) MOD 2 = 0 THEN
    // Shift the note, 16 bits with a sign
    nPlace := Setting(nInstrument, 18 + nPart * 16) + Setting(nInstrument, 19 + nPart * 16) * 256;
    IF nPlace >= 32768 THEN
        nPlace := nPlace - 65536;
    END_IF
    nNote := nNote + nPlace;
END_IF
WHILE nNote < 0 DO
    nNote := nNote + 12;
END_WHILE
WHILE nNote > 95 DO
    nNote := nNote - 12;
END_WHILE

// 32 places per note. The second voice is a little out of tune, that sounds fuller
nPlace := 64 + 32 * nNote + arTracks[arVoices[v].nTrack].nBend;
IF nPart = 1 THEN
    nPlace := nPlace + Setting(nInstrument, 2) / 2 - 64;
END_IF
nPlace := MAX(0, nPlace);
IF nPlace < 284 THEN
    nTone := INT_TO_DINT(ariTones[nPlace]);
ELSE
    nTone := INT_TO_DINT(ariTones[284 + (nPlace - 284) MOD 384]) + MIN(7, (nPlace - 284) / 384) * 1024;
END_IF
IF nTone <> arVoices[v].nTone THEN
    arVoices[v].nTone := nTone;
    fbOpl.WriteRegister(16#A0 + v, nTone MOD 256);
    fbOpl.WriteRegister(16#B0 + v, nTone / 256 + 32);
END_IF
''', None),
("fb", "FB_DoomWaveFile", '''// Looks if the SoundFont is on the PLC. Reads it into memory when it is wanted for
// the first time, a piece per call.
FUNCTION_BLOCK FB_DoomWaveFile
VAR_INPUT
    xWanted : BOOL; // read it into memory
END_VAR
VAR_OUTPUT
    xThere : BOOL; // the file is on the PLC
    xMissing : BOOL; // it is not, or it is not good
    udiError : UDINT; // runtime error code, 16#FFFF = this is not a good SoundFont, 16#FFFE = no memory
    stSoundFont : ST_SoundFont;
END_VAR
VAR CONSTANT
    FILE_NAME : STRING(80) := 'TimGM6mb.sf2'; // in /var/opt/codesys/PlcLogic, next to doom1.wad
    PIECE : DINT := 65536;
    ROOM : DINT := 41943040; // the largest file that is accepted
END_VAR
VAR
    hFile : POINTER TO BYTE;
    xOpen : BOOL;
    udiResult : UDINT;
    nTry : DINT;
    sPath : STRING(80);
    tTried : LTIME;
    arnStart : ARRAY[0..2] OF DINT;
    pStart : POINTER TO DINT;
    nSize : DINT;
    nRoom : DINT;
    nPos : DINT;
    nGot : DINT;
    nPresets : DINT;
    nPresetsEnd : DINT;
END_VAR
''', '''IF stSoundFont.xReady THEN
    RETURN;
END_IF
IF NOT xOpen THEN
    IF xThere AND NOT xWanted THEN
        RETURN;
    END_IF
    OpenFile();
    IF NOT xOpen THEN
        RETURN;
    END_IF
    // The file says how long it is: RIFF, the size of the rest, sfbk
    nSize := 0;
    IF TO_DINT(SysFileRead(hFile, ADR(arnStart), 12, ADR(udiResult))) = 12 THEN
        IF (arnStart[0] = 16#46464952) AND (arnStart[2] = 16#6B626673) AND (arnStart[1] > 1000) AND (arnStart[1] < ROOM) THEN
            nSize := arnStart[1] + 8;
        END_IF
    END_IF
    IF nSize = 0 THEN
        GiveUp(16#FFFF);
        RETURN;
    END_IF
    xThere := TRUE;
    xMissing := FALSE;
    IF NOT xWanted THEN
        CloseFile();
        RETURN;
    END_IF
    IF (stSoundFont.pFile <> 0) AND (nRoom <> nSize) THEN
        FreeRoom();
    END_IF
    IF stSoundFont.pFile = 0 THEN
        stSoundFont.pFile := SysMemAllocData('DOOM', DINT_TO_UDINT(nSize), ADR(udiResult));
        nRoom := nSize;
    END_IF
    IF stSoundFont.pFile = 0 THEN
        GiveUp(16#FFFE);
        RETURN;
    END_IF
    pStart := ADR(stSoundFont.pFile[0]);
    pStart[0] := arnStart[0];
    pStart[1] := arnStart[1];
    pStart[2] := arnStart[2];
    nPos := 12;
END_IF

nGot := MIN(PIECE, nSize - nPos);
nGot := TO_DINT(SysFileRead(hFile, ADR(stSoundFont.pFile[nPos]), DINT_TO_UDINT(nGot), ADR(udiResult)));
IF nGot <= 0 THEN
    GiveUp(16#FFFF);
    RETURN;
END_IF
nPos := nPos + nGot;
IF nPos >= nSize THEN
    IF FindParts() THEN
        CloseFile();
        udiError := 0;
        stSoundFont.xReady := TRUE;
    ELSE
        GiveUp(16#FFFF);
    END_IF
END_IF
''', None),
("method", "OpenFile", '''// ---- the runtime may or may not allow full paths, so try all three ways
METHOD PRIVATE OpenFile
''', '''IF LTIME() - tTried < LTIME#1S THEN
    RETURN;
END_IF
IF nTry = 0 THEN
    sPath := FILE_NAME;
ELSIF nTry = 1 THEN
    sPath := CONCAT('$$PlcLogic$$/', FILE_NAME);
ELSE
    sPath := CONCAT('/var/opt/codesys/PlcLogic/', FILE_NAME);
END_IF
udiResult := 1;
hFile := SysFileOpen(sPath, ACCESS_MODE.AM_READ, ADR(udiResult));
IF udiResult = 0 THEN
    xOpen := TRUE;
    RETURN;
END_IF
udiError := udiResult;
nTry := nTry + 1;
IF nTry > 2 THEN
    nTry := 0;
    tTried := LTIME();
    xThere := FALSE;
    xMissing := TRUE;
END_IF
''', None),
("method", "CloseFile", '''METHOD PRIVATE CloseFile
VAR
    udiClose : UDINT;
END_VAR
''', '''udiClose := SysFileClose(hFile);
xOpen := FALSE;
''', None),
("method", "GiveUp", '''// ---- not a good file: close it, and try again in a second
METHOD PRIVATE GiveUp
VAR_INPUT
    udiWhy : UDINT;
END_VAR
''', '''CloseFile();
udiError := udiWhy;
xThere := FALSE;
xMissing := TRUE;
tTried := LTIME();
''', None),
("method", "FreeRoom", '''METHOD PRIVATE FreeRoom
VAR
    udiFree : UDINT;
END_VAR
''', '''udiFree := SysMemFreeData('DOOM', stSoundFont.pFile);
stSoundFont.pFile := 0;
''', None),
("method", "FindParts", '''// ---- a SoundFont is a list of parts: 4 letters, a size, and the data. FALSE = something is missing
METHOD PRIVATE FindParts : BOOL
VAR
    nAt : DINT;
    nPart : DINT;
    nPreset : DINT;
    nBank : DINT;
    nNumber : DINT;
    nFound : DINT;
    j : DINT;
END_VAR
''', '''FindParts := FALSE;
nAt := 12; // behind RIFF, the size and sfbk
WHILE nAt <= nSize - 8 DO
    nPart := Number4(nAt + 4);
    IF (nPart < 0) OR (nPart > nSize - nAt - 8) THEN
        RETURN;
    END_IF
    IF HasName(nAt, 'LIST') THEN
        nAt := nAt + 12; // a list has its parts inside
    ELSE
        IF HasName(nAt, 'smpl') THEN
            stSoundFont.nSamples := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'phdr') THEN
            nPresets := nAt + 8;
            nPresetsEnd := nAt + 8 + nPart;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'pbag') THEN
            stSoundFont.nPresetBags := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'pgen') THEN
            stSoundFont.nPresetSettings := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'inst') THEN
            stSoundFont.nInstruments := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'ibag') THEN
            stSoundFont.nInstrumentBags := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'igen') THEN
            stSoundFont.nInstrumentSettings := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'imod') THEN
            stSoundFont.nInstrumentLinks := nAt + 8;
            nFound := nFound + 1;
        ELSIF HasName(nAt, 'shdr') THEN
            stSoundFont.nHeaders := nAt + 8;
            nFound := nFound + 1;
        END_IF
        nAt := nAt + 8 + nPart + nPart MOD 2;
    END_IF
END_WHILE
IF nFound <> 9 THEN
    RETURN;
END_IF

// Bank 0 has the 128 instruments, bank 128 the drums
FOR j := 0 TO 128 DO
    stSoundFont.arnPresets[j] := -1;
END_FOR
nPreset := nPresets;
WHILE nPreset < nPresetsEnd - 38 DO // the last one only marks the end
    nNumber := BYTE_TO_DINT(stSoundFont.pFile[nPreset + 20]) + BYTE_TO_DINT(stSoundFont.pFile[nPreset + 21]) * 256;
    nBank := BYTE_TO_DINT(stSoundFont.pFile[nPreset + 22]) + BYTE_TO_DINT(stSoundFont.pFile[nPreset + 23]) * 256;
    IF (nBank = 0) AND (nNumber < 128) THEN
        stSoundFont.arnPresets[nNumber] := nPreset;
    ELSIF (nBank = 128) AND (nNumber = 0) THEN
        stSoundFont.arnPresets[128] := nPreset;
    END_IF
    nPreset := nPreset + 38;
END_WHILE
FindParts := TRUE;
''', "BOOL"),
("method", "Number4", '''// ---- a number of 4 bytes
METHOD PRIVATE Number4 : DINT
VAR_INPUT
    nAt : DINT;
END_VAR
VAR
    pNumber : POINTER TO DINT;
END_VAR
''', '''pNumber := ADR(stSoundFont.pFile[nAt]);
Number4 := pNumber^;
''', "DINT"),
("method", "HasName", '''METHOD PRIVATE HasName : BOOL
VAR_INPUT
    nAt : DINT;
    sName : STRING(4);
END_VAR
VAR
    j : DINT;
END_VAR
''', '''HasName := TRUE;
FOR j := 0 TO 3 DO
    IF stSoundFont.pFile[nAt + j] <> sName[j] THEN
        HasName := FALSE;
    END_IF
END_FOR
''', "BOOL"),
("method", "FB_Exit", '''// ---- called by CODESYS before a download or reset: close the file, give the memory back
METHOD FB_Exit : BOOL
VAR_INPUT
    bInCopyCode : BOOL;
END_VAR
''', '''IF NOT bInCopyCode THEN
    IF xOpen THEN
        CloseFile();
    END_IF
    stSoundFont.xReady := FALSE;
    IF stSoundFont.pFile <> 0 THEN
        FreeRoom();
    END_IF
END_IF
FB_Exit := TRUE;
''', "BOOL"),
("fb", "FB_DoomWaveCard", '''// A music card like the Sound Blaster AWE32 of 1994: plays recordings of real
// instruments, 32 at the same time, in stereo. They come from a SoundFont, the
// file format of that card. Every call gives the next nSamples samples.
// Follows the SoundFont 2 specification and, where that leaves a choice,
// FluidSynth, Copyright (C) Peter Hanappe and others (LGPL 2.1 or later).
// It does what the card does with a song of DOOM, without reverb and chorus.
FUNCTION_BLOCK FB_DoomWaveCard
VAR_INPUT
    pFont : POINTER TO ST_SoundFont; // must be set before every use
    nSamples : DINT; // 1..64
END_VAR
VAR_OUTPUT
    ariOut : ARRAY[0..63] OF INT; // left
    ariRight : ARRAY[0..63] OF INT;
    nPlaying : DINT; // voices in use
END_VAR
VAR
    rMenuVolume : REAL; // the setting of the menu, 0..1
    arTracks : ARRAY[0..15] OF ST_WaveTrack;
    arVoices : ARRAY[0..31] OF ST_WaveVoice;
    udiNotes : UDINT;
    arrLeft : ARRAY[0..63] OF REAL;
    arrRight : ARRAY[0..63] OF REAL;
    arrPart : ARRAY[0..63] OF REAL;
    arrCurve : ARRAY[0..1023] OF REAL; // 4 numbers for each of 256 places between two samples
    arnPreset : ARRAY[0..60] OF DINT; // the settings of a part of a preset
    arnPresetAll : ARRAY[0..60] OF DINT; // for all its parts
    arnSetting : ARRAY[0..60] OF DINT; // the same for an instrument
    arnSettingAll : ARRAY[0..60] OF DINT;
    v : DINT;
    i : DINT;
END_VAR
VAR CONSTANT
    RATE : REAL := 49716.0; // samples per second, the same as the Yamaha chip
    DRUMS : DINT := 15; // the track with the drums
    LOUDEST : REAL := 0.35; // so that it is about as loud as the Yamaha chip, and 32 voices still fit
    ONE_CENT : REAL := 0.00057762265; // the logarithm of 2, divided by 1200
    ONE_CB : REAL := 0.0115129255; // the logarithm of 10, divided by 200
END_VAR
''', '''FOR i := 0 TO nSamples - 1 DO
    arrLeft[i] := 0.0;
    arrRight[i] := 0.0;
END_FOR
nPlaying := 0;
FOR v := 0 TO 31 DO
    IF arVoices[v].nTrack >= 0 THEN
        PlayVoice();
        nPlaying := nPlaying + 1;
    END_IF
END_FOR
FOR i := 0 TO nSamples - 1 DO
    ariOut[i] := REAL_TO_INT(LIMIT(-32767.0, arrLeft[i], 32767.0));
    ariRight[i] := REAL_TO_INT(LIMIT(-32767.0, arrRight[i], 32767.0));
END_FOR
''', None),
("method", "Start", '''// ---- all voices are free
METHOD Start
VAR
    j : DINT;
    rB : REAL;
END_VAR
''', '''FOR j := 0 TO 31 DO
    arVoices[j].nTrack := -1;
END_FOR
// A smooth line through 4 samples
FOR j := 0 TO 255 DO
    rB := DINT_TO_REAL(j) / 256.0;
    arrCurve[j * 4] := rB * (-0.5 + rB * (1.0 - 0.5 * rB));
    arrCurve[j * 4 + 1] := 1.0 + rB * rB * (1.5 * rB - 2.5);
    arrCurve[j * 4 + 2] := rB * (0.5 + rB * (2.0 - 1.5 * rB));
    arrCurve[j * 4 + 3] := 0.5 * rB * rB * (rB - 1.0);
END_FOR
''', None),
("method", "StartSong", '''// ---- a new song, or the same one again
METHOD StartSong
VAR
    j : DINT;
END_VAR
''', '''StopSong();
FOR j := 0 TO 15 DO
    arTracks[j].nInstrument := 0;
    arTracks[j].nVolume := 100;
    arTracks[j].nExpression := 127;
    arTracks[j].nPan := 64;
    arTracks[j].nBend := 0;
    arTracks[j].nTremble := 0;
    arTracks[j].nLoudness := 127;
    arTracks[j].xPedal := FALSE;
END_FOR
''', None),
("method", "StopSong", '''// ---- all keys up
METHOD StopSong
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 15 DO
    arTracks[j].xPedal := FALSE;
    ReleaseKey(j, -1);
END_FOR
''', None),
("method", "Pause", '''// ---- the notes stop
METHOD Pause
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 15 DO
    ReleaseKey(j, -1);
END_FOR
''', None),
("method", "SetMenuVolume", '''// ---- the setting of the menu
METHOD SetMenuVolume
VAR_INPUT
    nVolume : DINT; // 0..127
END_VAR
''', '''rMenuVolume := DINT_TO_REAL(nVolume) / 127.0;
''', None),
("method", "SetTrackInstrument", '''METHOD SetTrackInstrument
VAR_INPUT
    nTrack : DINT;
    nInstrument : DINT;
END_VAR
''', '''arTracks[nTrack].nInstrument := nInstrument;
''', None),
("method", "SetTrackVolume", '''METHOD SetTrackVolume
VAR_INPUT
    nTrack : DINT;
    nVolume : DINT; // 0..127
END_VAR
''', '''arTracks[nTrack].nVolume := nVolume;
''', None),
("method", "SetControl", '''// ---- the other controls of a song, with the numbers of DOOM
METHOD SetControl
VAR_INPUT
    nTrack : DINT;
    nControl : DINT;
    nValue : DINT; // 0..127
END_VAR
VAR
    j : DINT;
END_VAR
''', '''CASE nControl OF
    2:
        arTracks[nTrack].nTremble := nValue;
    4:
        arTracks[nTrack].nPan := nValue;
        FOR j := 0 TO 31 DO
            IF arVoices[j].nTrack = nTrack THEN
                SetPan(j);
            END_IF
        END_FOR
    5:
        arTracks[nTrack].nExpression := nValue;
    8:
        arTracks[nTrack].xPedal := nValue >= 64;
        IF nValue < 64 THEN
            FOR j := 0 TO 31 DO
                IF (arVoices[j].nTrack = nTrack) AND arVoices[j].xHeld THEN
                    ReleaseVoice(j);
                END_IF
            END_FOR
        END_IF
END_CASE
''', None),
("method", "BendTrack", '''// ---- the pitch wheel, two notes up or down at most
METHOD BendTrack
VAR_INPUT
    nTrack : DINT;
    nBend : DINT; // -128..127
END_VAR
''', '''arTracks[nTrack].nBend := nBend;
''', None),
("method", "ReleaseKey", '''// ---- a key goes up. -1 = all keys of this track
METHOD ReleaseKey
VAR_INPUT
    nTrack : DINT;
    nKey : DINT;
END_VAR
VAR
    j : DINT;
END_VAR
''', '''FOR j := 0 TO 31 DO
    IF (arVoices[j].nTrack = nTrack) AND ((arVoices[j].nKey = nKey) OR (nKey < 0)) AND NOT arVoices[j].xReleased THEN
        IF arTracks[nTrack].xPedal THEN
            arVoices[j].xHeld := TRUE;
        ELSE
            ReleaseVoice(j);
        END_IF
    END_IF
END_FOR
''', None),
("method", "ReleaseVoice", '''// ---- let a voice fade out
METHOD PRIVATE ReleaseVoice
VAR_INPUT
    j : DINT;
END_VAR
''', '''arVoices[j].xReleased := TRUE;
arVoices[j].xHeld := FALSE;
IF arVoices[j].nStage = 1 THEN
    // The attack is a straight line, the rest is in dB
    IF arVoices[j].rLevel > 0.00002 THEN
        arVoices[j].rLevel := MAX(0.0, 1.0 + LN(arVoices[j].rLevel) / (ONE_CB * 960.0));
    ELSE
        arVoices[j].rLevel := 0.0;
    END_IF
END_IF
arVoices[j].nStage := 4;
arVoices[j].nStage2 := 4;
IF arVoices[j].nLoop = 3 THEN
    arVoices[j].nLoop := 0; // play to the end
END_IF
''', None),
("method", "PressKey", '''// ---- a key goes down. Loudness -1 = the same as the key before on this track
METHOD PressKey
VAR_INPUT
    nTrack : DINT;
    nKey : DINT;
    nLoudness : DINT;
END_VAR
VAR
    nPreset : DINT;
    nBag : DINT;
    nLast : DINT;
    j : DINT;
    xFirst : BOOL;
END_VAR
''', '''IF nLoudness >= 0 THEN
    arTracks[nTrack].nLoudness := nLoudness;
END_IF
ReleaseKey(nTrack, nKey);
IF arTracks[nTrack].nLoudness = 0 THEN
    RETURN;
END_IF
IF nTrack = DRUMS THEN
    nPreset := pFont^.arnPresets[128];
ELSE
    nPreset := pFont^.arnPresets[arTracks[nTrack].nInstrument];
END_IF
IF nPreset < 0 THEN
    RETURN; // the SoundFont does not have this instrument
END_IF
udiNotes := udiNotes + 1;

// A preset is a list of parts, each with an instrument. The first part may be for all of them
FOR j := 0 TO 60 DO
    arnPresetAll[j] := 0;
END_FOR
nBag := Number2(nPreset + 24);
nLast := Number2(nPreset + 38 + 24) - 1;
xFirst := TRUE;
WHILE nBag <= nLast DO
    IF PartFits(pFont^.nPresetBags, pFont^.nPresetSettings, nBag, nKey, arTracks[nTrack].nLoudness) THEN
        arnPreset := arnPresetAll;
        arnPreset[41] := -1;
        ReadPart(pFont^.nPresetBags, pFont^.nPresetSettings, nBag, ADR(arnPreset));
        IF arnPreset[41] >= 0 THEN
            PlayInstrument(nTrack, nKey, arnPreset[41]);
        ELSIF xFirst THEN
            arnPresetAll := arnPreset;
        END_IF
    END_IF
    xFirst := FALSE;
    nBag := nBag + 1;
END_WHILE
''', None),
("method", "PlayInstrument", '''// ---- an instrument is also a list of parts, each with a recording
METHOD PRIVATE PlayInstrument
VAR_INPUT
    nTrack : DINT;
    nKey : DINT;
    nInstrument : DINT;
END_VAR
VAR
    nBag : DINT;
    nLast : DINT;
    j : DINT;
    xFirst : BOOL;
END_VAR
''', '''// What a setting is when the SoundFont does not say it
FOR j := 0 TO 60 DO
    arnSettingAll[j] := 0;
END_FOR
FOR j := 21 TO 38 DO
    arnSettingAll[j] := -12000; // times: almost 0
END_FOR
arnSettingAll[8] := 13500; // filter open
arnSettingAll[22] := 0;
arnSettingAll[24] := 0;
arnSettingAll[29] := 0;
arnSettingAll[31] := 0;
arnSettingAll[32] := 0;
arnSettingAll[37] := 0;
arnSettingAll[46] := -1;
arnSettingAll[47] := -1;
arnSettingAll[56] := 100;
arnSettingAll[58] := -1;
// These numbers are free in a SoundFont. Here they are for what a part can change
// about the controls: modulation to vibrato, modulation to the first wave, and pan
arnSettingAll[14] := 50;
arnSettingAll[18] := 0;
arnSettingAll[19] := 500;

nBag := Number2(pFont^.nInstruments + nInstrument * 22 + 20);
nLast := Number2(pFont^.nInstruments + nInstrument * 22 + 42) - 1;
xFirst := TRUE;
WHILE nBag <= nLast DO
    IF PartFits(pFont^.nInstrumentBags, pFont^.nInstrumentSettings, nBag, nKey, arTracks[nTrack].nLoudness) THEN
        arnSetting := arnSettingAll;
        arnSetting[53] := -1;
        ReadPart(pFont^.nInstrumentBags, pFont^.nInstrumentSettings, nBag, ADR(arnSetting));
        ReadLinks(nBag);
        IF arnSetting[53] >= 0 THEN
            // The preset adds to most settings
            FOR j := 5 TO 56 DO
                IF ((j < 41) AND (j <> 14) AND ((j < 18) OR (j > 19))) OR (j = 48) OR (j = 51) OR (j = 52) OR (j = 56) THEN
                    arnSetting[j] := arnSetting[j] + arnPreset[j];
                END_IF
            END_FOR
            StartVoice(nTrack, nKey);
        ELSIF xFirst THEN
            arnSettingAll := arnSetting;
        END_IF
    END_IF
    xFirst := FALSE;
    nBag := nBag + 1;
END_WHILE
''', None),
("method", "PartFits", '''// ---- is this part for this key and this loudness? Setting 43 is the lowest and highest key, 44 the loudness
METHOD PRIVATE PartFits : BOOL
VAR_INPUT
    nBags : DINT;
    nSettings : DINT;
    nBag : DINT;
    nKey : DINT;
    nLoudness : DINT;
END_VAR
VAR
    nAt : DINT;
    nEnd : DINT;
    nWhat : DINT;
    nCheck : DINT;
END_VAR
''', '''PartFits := FALSE;
nAt := nSettings + Number2(nBags + nBag * 4) * 4;
nEnd := nSettings + Number2(nBags + nBag * 4 + 4) * 4;
WHILE nAt < nEnd DO
    nWhat := Number2(nAt);
    IF (nWhat <> 43) AND (nWhat <> 44) THEN
        EXIT; // these two always come first
    END_IF
    nCheck := nKey;
    IF nWhat = 44 THEN
        nCheck := nLoudness;
    END_IF
    IF (nCheck < BYTE_TO_DINT(pFont^.pFile[nAt + 2])) OR (nCheck > BYTE_TO_DINT(pFont^.pFile[nAt + 3])) THEN
        RETURN;
    END_IF
    nAt := nAt + 4;
END_WHILE
PartFits := TRUE;
''', "BOOL"),
("method", "ReadPart", '''// ---- the settings of a part, each is a number and a value
METHOD PRIVATE ReadPart
VAR_INPUT
    nBags : DINT;
    nSettings : DINT;
    nBag : DINT;
    pTo : POINTER TO DINT;
END_VAR
VAR
    nAt : DINT;
    nEnd : DINT;
    nWhat : DINT;
    nValue : DINT;
END_VAR
''', '''nAt := nSettings + Number2(nBags + nBag * 4) * 4;
nEnd := nSettings + Number2(nBags + nBag * 4 + 4) * 4;
WHILE nAt < nEnd DO
    nWhat := Number2(nAt);
    nValue := Number2(nAt + 2);
    IF (nValue >= 32768) AND (nWhat <> 41) AND (nWhat <> 53) THEN
        nValue := nValue - 65536;
    END_IF
    IF nWhat <= 60 THEN
        pTo[nWhat] := nValue;
    END_IF
    nAt := nAt + 4;
END_WHILE
''', None),
("method", "ReadLinks", '''// ---- the controls of a part, each 10 bytes: from, to, how much, and a second from
METHOD PRIVATE ReadLinks
VAR_INPUT
    nBag : DINT;
END_VAR
VAR
    nAt : DINT;
    nEnd : DINT;
    nFrom : DINT;
    nTo : DINT;
    nValue : DINT;
END_VAR
''', '''nAt := pFont^.nInstrumentLinks + Number2(pFont^.nInstrumentBags + nBag * 4 + 2) * 10;
nEnd := pFont^.nInstrumentLinks + Number2(pFont^.nInstrumentBags + nBag * 4 + 6) * 10;
WHILE nAt < nEnd DO
    nFrom := Number2(nAt);
    nTo := Number2(nAt + 2);
    nValue := Number2(nAt + 4);
    IF nValue >= 32768 THEN
        nValue := nValue - 65536;
    END_IF
    IF (nFrom = 129) AND (nTo = 6) THEN
        arnSetting[14] := nValue;
    ELSIF (nFrom = 129) AND (nTo = 5) THEN
        arnSetting[18] := nValue;
    ELSIF (nFrom = 650) AND (nTo = 17) THEN
        arnSetting[19] := nValue;
    END_IF
    nAt := nAt + 10;
END_WHILE
''', None),
("method", "Number2", '''// ---- a number of 2 bytes
METHOD PRIVATE Number2 : DINT
VAR_INPUT
    nAt : DINT;
END_VAR
''', '''Number2 := BYTE_TO_DINT(pFont^.pFile[nAt]) + BYTE_TO_DINT(pFont^.pFile[nAt + 1]) * 256;
''', "DINT"),
("method", "StartVoice", '''// ---- start a recording with the settings of arnSetting
METHOD PRIVATE StartVoice
VAR_INPUT
    nTrack : DINT;
    nKey : DINT;
END_VAR
VAR
    n : DINT;
    j : DINT;
    nHeader : DINT;
    nRoot : DINT;
    nTune : DINT;
    nPlayKey : DINT;
    nLoud : DINT;
    pNumber : POINTER TO DINT;
END_VAR
''', '''IF arnSetting[57] > 0 THEN
    FOR j := 0 TO 31 DO
        IF (arVoices[j].nTrack = nTrack) AND (arVoices[j].nGroup = arnSetting[57]) AND (arVoices[j].udiNo <> udiNotes) THEN
            ReleaseVoice(j);
            arVoices[j].rRelease := 1.0 / (0.05 * RATE); // quickly
        END_IF
    END_FOR
END_IF
n := FreeVoice();

nHeader := pFont^.nHeaders + arnSetting[53] * 46;
IF Number2(nHeader + 44) >= 32768 THEN
    RETURN; // in the memory of the real card, not in the file
END_IF
nPlayKey := nKey;
IF arnSetting[46] >= 0 THEN
    nPlayKey := arnSetting[46];
END_IF
nLoud := arTracks[nTrack].nLoudness;
IF arnSetting[47] >= 0 THEN
    nLoud := arnSetting[47];
END_IF

pNumber := ADR(pFont^.pFile[nHeader + 20]);
arVoices[n].nPos := pNumber[0] + arnSetting[0] + arnSetting[4] * 32768;
arVoices[n].nEnd := pNumber[1] + arnSetting[1] + arnSetting[12] * 32768;
arVoices[n].nLoopStart := pNumber[2] + arnSetting[2] + arnSetting[45] * 32768;
arVoices[n].nLoopEnd := pNumber[3] + arnSetting[3] + arnSetting[50] * 32768;
arVoices[n].rRatio := DINT_TO_REAL(pNumber[4]) / RATE;
arVoices[n].dwRest := 0;
arVoices[n].nLoop := arnSetting[54] MOD 4;
IF (arVoices[n].nLoop = 2) OR (arVoices[n].nLoopEnd <= arVoices[n].nLoopStart + 1) THEN
    arVoices[n].nLoop := 0;
END_IF
IF (arVoices[n].nEnd <= arVoices[n].nPos + 8) OR (arVoices[n].nPos < 1) THEN
    RETURN;
END_IF

// The pitch: how far is the key from the note that was recorded
nRoot := arnSetting[58];
IF nRoot < 0 THEN
    nRoot := BYTE_TO_DINT(pFont^.pFile[nHeader + 40]);
END_IF
nTune := BYTE_TO_DINT(pFont^.pFile[nHeader + 41]);
IF nTune > 127 THEN
    nTune := nTune - 256;
END_IF
arVoices[n].rCents := DINT_TO_REAL((nPlayKey - nRoot) * arnSetting[56] + arnSetting[51] * 100 + arnSetting[52] + nTune);
arVoices[n].rLastCents := -100000.0;

// The volume. The real card took 0.4 of what the file asks for, and instruments are made for that
arVoices[n].rLoudness := 0.4 * DINT_TO_REAL(MAX(0, arnSetting[48])) + Softer(nLoud);
arVoices[n].rVolume := 0.0;
arVoices[n].nStage := 0;
arVoices[n].rLevel := 0.0;
arVoices[n].nTimer := TimeOf(arnSetting[33]);
arVoices[n].rAttack := 1.0 / DINT_TO_REAL(TimeOf(arnSetting[34]) + 1);
arVoices[n].nHold := TimeOf(arnSetting[35] + arnSetting[39] * (60 - nPlayKey));
arVoices[n].rDecay := 1.0 / DINT_TO_REAL(TimeOf(arnSetting[36] + arnSetting[40] * (60 - nPlayKey)) + 1);
arVoices[n].rSustain := LIMIT(0.0, 1.0 - 0.001 * DINT_TO_REAL(arnSetting[37]), 1.0);
arVoices[n].rRelease := 1.0 / DINT_TO_REAL(TimeOf(MAX(arnSetting[38], -7200)) + 1);

arVoices[n].nStage2 := 0;
arVoices[n].rLevel2 := 0.0;
arVoices[n].nTimer2 := TimeOf(arnSetting[25]);
arVoices[n].rAttack2 := 1.0 / DINT_TO_REAL(TimeOf(arnSetting[26]) + 1);
arVoices[n].nHold2 := TimeOf(arnSetting[27] + arnSetting[31] * (60 - nPlayKey));
arVoices[n].rDecay2 := 1.0 / DINT_TO_REAL(TimeOf(arnSetting[28] + arnSetting[32] * (60 - nPlayKey)) + 1);
arVoices[n].rSustain2 := LIMIT(0.0, 1.0 - 0.001 * DINT_TO_REAL(arnSetting[29]), 1.0);
arVoices[n].rRelease2 := 1.0 / DINT_TO_REAL(TimeOf(arnSetting[30]) + 1);
arVoices[n].rPitch2 := DINT_TO_REAL(arnSetting[7]);
arVoices[n].rFilter2 := DINT_TO_REAL(arnSetting[11]);

arVoices[n].nWaitA := TimeOf(arnSetting[21]);
arVoices[n].rWaveA := 0.0;
arVoices[n].rStepA := 4.0 * 8.176 * EXP(ONE_CENT * DINT_TO_REAL(arnSetting[22])) / RATE;
arVoices[n].rPitchA := DINT_TO_REAL(arnSetting[5]);
arVoices[n].rFilterA := DINT_TO_REAL(arnSetting[10]);
arVoices[n].rVolumeA := DINT_TO_REAL(arnSetting[13]);
arVoices[n].nWaitB := TimeOf(arnSetting[23]);
arVoices[n].rWaveB := 0.0;
arVoices[n].rStepB := 4.0 * 8.176 * EXP(ONE_CENT * DINT_TO_REAL(arnSetting[24])) / RATE;
arVoices[n].rPitchB := DINT_TO_REAL(arnSetting[6]);
arVoices[n].rTrembleA := DINT_TO_REAL(arnSetting[18]) / 128.0;
arVoices[n].rTrembleB := DINT_TO_REAL(arnSetting[14]) / 128.0;

// The filter. Its cutoff is an absolute pitch in cents
arVoices[n].rCutoff := DINT_TO_REAL(arnSetting[8]);
arVoices[n].xFilter := (arnSetting[8] < 13500) OR (arnSetting[9] > 0) OR (arnSetting[10] <> 0) OR (arnSetting[11] <> 0);
arVoices[n].rLastCutoff := -1.0;
arVoices[n].rSharp := EXP(ONE_CB * (DINT_TO_REAL(LIMIT(0, arnSetting[9], 960)) - 30.1));
arVoices[n].rGain := 1.0 / SQRT(arVoices[n].rSharp);
arVoices[n].rOld1 := 0.0;
arVoices[n].rOld2 := 0.0;

arVoices[n].rPan := DINT_TO_REAL(arnSetting[17]);
arVoices[n].rPanTrack := DINT_TO_REAL(arnSetting[19]) / 64.0;
arVoices[n].nKey := nKey;
arVoices[n].nGroup := arnSetting[57];
arVoices[n].udiNo := udiNotes;
arVoices[n].xReleased := FALSE;
arVoices[n].xHeld := FALSE;
arVoices[n].nTrack := nTrack;
SetPan(n);
''', None),
("method", "FreeVoice", '''// ---- a free voice, or else the softest that is fading out, or else the oldest
METHOD PRIVATE FreeVoice : DINT
VAR
    j : DINT;
    nSoftest : DINT;
    nOldest : DINT;
END_VAR
''', '''nSoftest := -1;
FOR j := 0 TO 31 DO
    IF arVoices[j].nTrack < 0 THEN
        FreeVoice := j;
        RETURN;
    END_IF
    IF arVoices[j].xReleased THEN
        IF nSoftest < 0 THEN
            nSoftest := j;
        ELSIF arVoices[j].rVolume < arVoices[nSoftest].rVolume THEN
            nSoftest := j;
        END_IF
    END_IF
    IF arVoices[j].udiNo < arVoices[nOldest].udiNo THEN
        nOldest := j;
    END_IF
END_FOR
FreeVoice := nOldest;
IF nSoftest >= 0 THEN
    FreeVoice := nSoftest;
END_IF
arVoices[FreeVoice].nTrack := -1;
''', "DINT"),
("method", "TimeOf", '''// ---- a time of a SoundFont in samples: 0 = one second, 1200 = twice as long
METHOD PRIVATE TimeOf : DINT
VAR_INPUT
    nTime : DINT;
END_VAR
''', '''TimeOf := 0;
IF nTime >= -12000 THEN
    TimeOf := REAL_TO_DINT(RATE * EXP(ONE_CENT * DINT_TO_REAL(MIN(nTime, 8000))));
END_IF
''', "DINT"),
("method", "Softer", '''// ---- a volume of 0..127 as attenuation in 1/10 dB
METHOD PRIVATE Softer : REAL
VAR_INPUT
    nVolume : DINT;
END_VAR
''', '''Softer := 960.0;
IF nVolume > 0 THEN
    Softer := MIN(960.0, 2.0 * LN(127.0 / DINT_TO_REAL(nVolume)) / ONE_CB);
END_IF
''', "REAL"),
("method", "SetPan", '''// ---- left and right: together always the same power
METHOD PRIVATE SetPan
VAR_INPUT
    j : DINT;
END_VAR
VAR
    rB : REAL;
END_VAR
''', '''rB := arVoices[j].rPan + DINT_TO_REAL(arTracks[arVoices[j].nTrack].nPan - 64) * arVoices[j].rPanTrack;
rB := (LIMIT(-500.0, rB, 500.0) + 500.0) * 0.00157079633;
arVoices[j].rLeft := COS(rB);
arVoices[j].rRight := SIN(rB);
''', None),
("method", "PlayVoice", '''// ---- add the next samples of voice v
METHOD PRIVATE PlayVoice
VAR
    nTrack : DINT;
    n : DINT;
    rB : REAL;
    rA : REAL;
    r2 : REAL;
    rCents : REAL;
    rCut : REAL;
    rTarget : REAL;
    rVol : REAL;
    rVolStep : REAL;
    dwStep : DWORD;
    dwRest : DWORD;
    nPos : DINT;
    nPlace : DINT;
    nLoopEnd : DINT;
    nLoopSize : DINT;
    nEnd : DINT;
    xEnds : BOOL;
    piSamples : POINTER TO INT;
END_VAR
''', '''nTrack := arVoices[v].nTrack;
piSamples := ADR(pFont^.pFile[pFont^.nSamples]);
MoveEnvelopes();

// The first slow wave
rB := 0.0;
rA := 0.0;
IF arVoices[v].nWaitA > 0 THEN
    arVoices[v].nWaitA := arVoices[v].nWaitA - nSamples;
ELSE
    arVoices[v].rWaveA := arVoices[v].rWaveA + arVoices[v].rStepA * DINT_TO_REAL(nSamples);
    IF arVoices[v].rWaveA >= 4.0 THEN
        arVoices[v].rWaveA := arVoices[v].rWaveA - 4.0;
    END_IF
    rA := Triangle(arVoices[v].rWaveA);
END_IF
IF arVoices[v].nWaitB > 0 THEN
    arVoices[v].nWaitB := arVoices[v].nWaitB - nSamples;
ELSE
    arVoices[v].rWaveB := arVoices[v].rWaveB + arVoices[v].rStepB * DINT_TO_REAL(nSamples);
    IF arVoices[v].rWaveB >= 4.0 THEN
        arVoices[v].rWaveB := arVoices[v].rWaveB - 4.0;
    END_IF
    rB := Triangle(arVoices[v].rWaveB);
END_IF

// The attack of the second envelope is a curve
r2 := arVoices[v].rLevel2;
IF arVoices[v].nStage2 = 1 THEN
    r2 := MAX(0.0, 1.0 + LN(MAX(r2, 0.000001)) / (ONE_CB * 480.0));
END_IF

// The pitch
rCents := arVoices[v].rCents + r2 * arVoices[v].rPitch2;
rCents := rCents + rA * (arVoices[v].rPitchA + DINT_TO_REAL(arTracks[nTrack].nTremble) * arVoices[v].rTrembleA);
rCents := rCents + rB * (arVoices[v].rPitchB + DINT_TO_REAL(arTracks[nTrack].nTremble) * arVoices[v].rTrembleB);
rCents := rCents + DINT_TO_REAL(arTracks[nTrack].nBend) * 1.5625;
IF rCents <> arVoices[v].rLastCents THEN
    arVoices[v].rLastCents := rCents;
    arVoices[v].dwStep := DINT_TO_DWORD(REAL_TO_DINT(MIN(16.0, arVoices[v].rRatio * EXP(ONE_CENT * rCents)) * 65536.0));
END_IF

// The volume. At the attack a straight line, after that in dB
rTarget := arVoices[v].rLoudness - rA * arVoices[v].rVolumeA;
rTarget := rTarget + Softer(arTracks[nTrack].nVolume) + Softer(arTracks[nTrack].nExpression);
IF arVoices[v].nStage = 0 THEN
    rTarget := 0.0;
ELSIF arVoices[v].nStage = 1 THEN
    rTarget := arVoices[v].rLevel * EXP(-ONE_CB * rTarget);
ELSE
    rTarget := EXP(-ONE_CB * (rTarget + 960.0 * (1.0 - arVoices[v].rLevel)));
END_IF
xEnds := (arVoices[v].nStage >= 3) AND (960.0 * arVoices[v].rLevel <= arVoices[v].rLoudness);
IF xEnds THEN
    rTarget := 0.0;
END_IF
rVol := arVoices[v].rVolume;
arVoices[v].rVolume := rTarget;
rVolStep := (rTarget - rVol) / DINT_TO_REAL(nSamples);

// The recording at this pitch
dwStep := arVoices[v].dwStep;
dwRest := arVoices[v].dwRest;
nPos := arVoices[v].nPos;
nEnd := arVoices[v].nEnd - 2;
nLoopEnd := 2147483647;
IF arVoices[v].nLoop > 0 THEN
    nLoopEnd := arVoices[v].nLoopEnd;
    nLoopSize := nLoopEnd - arVoices[v].nLoopStart;
END_IF
FOR n := 0 TO nSamples - 1 DO
    IF nPos >= nLoopEnd THEN
        nPos := nPos - nLoopSize;
        IF nPos >= nLoopEnd THEN
            nPos := nLoopEnd - 1; // a very short loop at a very high pitch
        END_IF
    ELSIF nPos >= nEnd THEN
        IF nLoopEnd = 2147483647 THEN
            xEnds := TRUE;
            arrPart[n] := 0.0;
            CONTINUE;
        END_IF
    END_IF
    nPlace := DWORD_TO_DINT(SHR(dwRest, 8)) * 4;
    arrPart[n] := INT_TO_REAL(piSamples[nPos - 1]) * arrCurve[nPlace] + INT_TO_REAL(piSamples[nPos]) * arrCurve[nPlace + 1] + INT_TO_REAL(piSamples[nPos + 1]) * arrCurve[nPlace + 2] + INT_TO_REAL(piSamples[nPos + 2]) * arrCurve[nPlace + 3];
    dwRest := dwRest + dwStep;
    nPos := nPos + DWORD_TO_DINT(SHR(dwRest, 16));
    dwRest := dwRest AND 16#FFFF;
END_FOR
arVoices[v].dwRest := dwRest;
arVoices[v].nPos := nPos;

IF arVoices[v].xFilter THEN
    rCut := arVoices[v].rCutoff + rA * arVoices[v].rFilterA + r2 * arVoices[v].rFilter2;
    IF ABS(rCut - arVoices[v].rLastCutoff) > 1.0 THEN
        arVoices[v].rLastCutoff := rCut;
        SetFilter(rCut);
    END_IF
    Filter();
    r2 := LOUDEST * rMenuVolume;
ELSE
    r2 := LOUDEST * rMenuVolume * arVoices[v].rGain; // it is open, but as loud as with the filter
END_IF

rA := arVoices[v].rLeft * r2;
rB := arVoices[v].rRight * r2;
FOR n := 0 TO nSamples - 1 DO
    rTarget := arrPart[n] * rVol;
    arrLeft[n] := arrLeft[n] + rTarget * rA;
    arrRight[n] := arrRight[n] + rTarget * rB;
    rVol := rVol + rVolStep;
END_FOR
IF xEnds THEN
    arVoices[v].nTrack := -1;
END_IF
''', None),
("method", "Triangle", '''// ---- a slow wave: 0..4 is one round, it starts at 0 and goes up
METHOD PRIVATE Triangle : REAL
VAR_INPUT
    rAt : REAL;
END_VAR
''', '''IF rAt < 1.0 THEN
    Triangle := rAt;
ELSIF rAt < 3.0 THEN
    Triangle := 2.0 - rAt;
ELSE
    Triangle := rAt - 4.0;
END_IF
''', "REAL"),
("method", "MoveEnvelopes", '''// ---- delay, attack, hold, decay to the sustain level, and release when the key goes up
METHOD PRIVATE MoveEnvelopes
VAR
    rTime : REAL;
END_VAR
''', '''rTime := DINT_TO_REAL(nSamples);
IF arVoices[v].nStage = 0 THEN
    arVoices[v].nTimer := arVoices[v].nTimer - nSamples;
    IF arVoices[v].nTimer < 0 THEN
        arVoices[v].nStage := 1;
    END_IF
END_IF
CASE arVoices[v].nStage OF
    1:
        arVoices[v].rLevel := arVoices[v].rLevel + arVoices[v].rAttack * rTime;
        IF arVoices[v].rLevel >= 1.0 THEN
            arVoices[v].rLevel := 1.0;
            arVoices[v].nStage := 2;
            arVoices[v].nTimer := arVoices[v].nHold;
        END_IF
    2:
        arVoices[v].nTimer := arVoices[v].nTimer - nSamples;
        IF arVoices[v].nTimer < 0 THEN
            arVoices[v].nStage := 3;
        END_IF
    3:
        arVoices[v].rLevel := MAX(arVoices[v].rSustain, arVoices[v].rLevel - arVoices[v].rDecay * rTime);
    4:
        arVoices[v].rLevel := MAX(0.0, arVoices[v].rLevel - arVoices[v].rRelease * rTime);
END_CASE

IF arVoices[v].nStage2 = 0 THEN
    arVoices[v].nTimer2 := arVoices[v].nTimer2 - nSamples;
    IF arVoices[v].nTimer2 < 0 THEN
        arVoices[v].nStage2 := 1;
    END_IF
END_IF
CASE arVoices[v].nStage2 OF
    1:
        arVoices[v].rLevel2 := arVoices[v].rLevel2 + arVoices[v].rAttack2 * rTime;
        IF arVoices[v].rLevel2 >= 1.0 THEN
            arVoices[v].rLevel2 := 1.0;
            arVoices[v].nStage2 := 2;
            arVoices[v].nTimer2 := arVoices[v].nHold2;
        END_IF
    2:
        arVoices[v].nTimer2 := arVoices[v].nTimer2 - nSamples;
        IF arVoices[v].nTimer2 < 0 THEN
            arVoices[v].nStage2 := 3;
        END_IF
    3:
        arVoices[v].rLevel2 := MAX(arVoices[v].rSustain2, arVoices[v].rLevel2 - arVoices[v].rDecay2 * rTime);
    4:
        arVoices[v].rLevel2 := MAX(0.0, arVoices[v].rLevel2 - arVoices[v].rRelease2 * rTime);
END_CASE
''', None),
("method", "SetFilter", '''// ---- a low pass filter of 12 dB per octave
METHOD PRIVATE SetFilter
VAR_INPUT
    rCut : REAL; // cents above 8.176 Hz
END_VAR
VAR
    rAngle : REAL;
    rAlpha : REAL;
    rCos : REAL;
END_VAR
''', '''rAngle := 6.28318531 * LIMIT(5.0, 8.176 * EXP(ONE_CENT * LIMIT(1500.0, rCut, 13500.0)), 0.45 * RATE) / RATE;
rCos := COS(rAngle);
rAlpha := SIN(rAngle) / (2.0 * arVoices[v].rSharp);
arVoices[v].rA1 := -2.0 * rCos / (1.0 + rAlpha);
arVoices[v].rA2 := (1.0 - rAlpha) / (1.0 + rAlpha);
arVoices[v].rB1 := (1.0 - rCos) / (1.0 + rAlpha) * arVoices[v].rGain;
''', None),
("method", "Filter", '''METHOD PRIVATE Filter
VAR
    n : DINT;
    rA1 : REAL;
    rA2 : REAL;
    rB1 : REAL;
    rNew : REAL;
    rOld1 : REAL;
    rOld2 : REAL;
END_VAR
''', '''rA1 := arVoices[v].rA1;
rA2 := arVoices[v].rA2;
rB1 := arVoices[v].rB1;
rOld1 := arVoices[v].rOld1;
rOld2 := arVoices[v].rOld2;
FOR n := 0 TO nSamples - 1 DO
    rNew := arrPart[n] - rA1 * rOld1 - rA2 * rOld2;
    arrPart[n] := rB1 * (0.5 * (rNew + rOld2) + rOld1);
    rOld2 := rOld1;
    rOld1 := rNew;
END_FOR
IF ABS(rOld1) < 0.000001 THEN
    rOld1 := 0.0; // very small numbers are slow
END_IF
arVoices[v].rOld1 := rOld1;
arVoices[v].rOld2 := rOld2;
''', None),
("fb", "FB_DoomSong", '''// Plays the song that the game wants, on the music card that is chosen. Every
// call adds the samples of the time that passed since the call before.
FUNCTION_BLOCK FB_DoomSong
VAR_INPUT
    pFont : POINTER TO ST_SoundFont; // the instruments of the wavetable card
END_VAR
VAR
    fbOplCard : FB_DoomOplCard;
    fbWaveCard : FB_DoomWaveCard;
    eCard : E_SoundCard := E_SoundCard.OFF; // the card that plays now
    ariPart : ARRAY[0..63] OF INT; // the newest samples of the card, left
    ariPartRight : ARRAY[0..63] OF INT;
    udiPlace : UDINT;
    tNow : LTIME;
    tLast : LTIME;
    tPast : LTIME;
    liDue : LINT; // nanoseconds x RATE that still have to be made
    nDue : DINT;
    nPart : DINT;
    i : DINT;
    // The song: 140 steps per second
    nWanted : DINT; // what the game wants, read once per call
    nPlaying : DINT; // the song that plays, or has played
    xPlaying : BOOL;
    xPaused : BOOL;
    pSong : POINTER TO BYTE;
    nSongSize : DINT;
    nPos : DINT;
    nWait : DINT; // steps until the next notes
    nToStep : DINT; // samples until the next step
    nStepRest : DINT;
END_VAR
VAR CONSTANT
    // What Tell can tell the card
    CARD_START : DINT := 0;
    SONG_START : DINT := 1;
    SONG_STOP : DINT := 2;
    SONG_PAUSE : DINT := 3;
    MENU_VOLUME : DINT := 4; // nA = 0..127
    KEY_UP : DINT := 5; // nA = key, -1 = all
    KEY_DOWN : DINT := 6; // nA = key, nB = loudness, -1 = like the key before
    BEND : DINT := 7; // nA = -128..127
    INSTRUMENT : DINT := 8; // nA = 0..127
    TRACK_VOLUME : DINT := 9; // nA = 0..127
    CONTROL : DINT := 10; // nA = the number of the control, nB = its value
END_VAR
''', '''tNow := LTIME();
fbWaveCard.pFont := pFont;
IF eCard <> GVL_DoomGame.eSoundCard THEN
    // Another card, or off. The new card starts the song from the beginning
    IF NOT GVL_Doom.fbEngine.xReady THEN
        RETURN;
    END_IF
    IF (GVL_DoomGame.eSoundCard = E_SoundCard.WAVETABLE) AND NOT pFont^.xReady THEN
        RETURN; // still reading the instruments
    END_IF
    eCard := GVL_DoomGame.eSoundCard;
    Tell(CARD_START, 0, 0, 0);
    nPlaying := 0;
    xPlaying := FALSE;
    xPaused := FALSE;
    tLast := tNow;
END_IF
IF eCard = E_SoundCard.OFF THEN
    RETURN;
END_IF

Tell(MENU_VOLUME, 0, GVL_Doom.stLink.nMusicVolume * 8, 0);
nWanted := GVL_Doom.fbSounds.nSong;
IF nWanted <> nPlaying THEN
    ChangeSong();
END_IF
IF xPaused <> GVL_Doom.fbSounds.xSongPaused THEN
    xPaused := NOT xPaused;
    IF xPaused THEN
        Tell(SONG_PAUSE, 0, 0, 0);
    END_IF
END_IF

tPast := tNow - tLast;
tLast := tNow;
IF tPast > LTIME#50MS THEN
    tPast := LTIME#50MS; // the PLC stood still, the music did too
END_IF
liDue := liDue + LTIME_TO_LINT(tPast) * GVL_DoomGameMusic.RATE;
nDue := LINT_TO_DINT(liDue / 1000000000);
liDue := liDue MOD 1000000000;

WHILE nDue > 0 DO
    IF nToStep = 0 THEN
        IF xPlaying AND NOT xPaused THEN
            NextStep();
        END_IF
        nStepRest := nStepRest + GVL_DoomGameMusic.RATE;
        nToStep := nStepRest / 140;
        nStepRest := nStepRest MOD 140;
    END_IF
    nPart := MIN(64, MIN(nDue, nToStep));
    MakeMusic();
    FOR i := 0 TO nPart - 1 DO
        udiPlace := (GVL_DoomGameMusic.udiMade + DINT_TO_UDINT(i)) MOD 16384;
        GVL_DoomGameMusic.ariMusic[udiPlace] := ariPart[i];
        GVL_DoomGameMusic.ariMusicRight[udiPlace] := ariPartRight[i];
    END_FOR
    GVL_DoomGameMusic.udiMade := GVL_DoomGameMusic.udiMade + DINT_TO_UDINT(nPart);
    nToStep := nToStep - nPart;
    nDue := nDue - nPart;
END_WHILE
''', None),
("method", "Tell", '''// ---- tell the card what to do
METHOD PRIVATE Tell
VAR_INPUT
    nWhat : DINT;
    nTrack : DINT;
    nA : DINT;
    nB : DINT;
END_VAR
''', '''CASE eCard OF
    E_SoundCard.OPL2:
        CASE nWhat OF
            CARD_START:
                fbOplCard.pInstruments := GVL_Doom.fbFiles.W_LumpData(GVL_Doom.fbFiles.W_CheckNumForName('GENMIDI'));
                fbOplCard.Start();
            SONG_START:
                fbOplCard.StartSong();
            SONG_STOP:
                fbOplCard.StopSong();
            SONG_PAUSE:
                fbOplCard.Pause();
            MENU_VOLUME:
                fbOplCard.SetMenuVolume(nA);
            KEY_UP:
                fbOplCard.ReleaseKey(nTrack, nA);
            KEY_DOWN:
                fbOplCard.PressKey(nTrack, nA, nB);
            BEND:
                fbOplCard.BendTrack(nTrack, (nA + 128) / 2 - 64); // -64..63
            INSTRUMENT:
                fbOplCard.SetTrackInstrument(nTrack, nA);
            TRACK_VOLUME:
                fbOplCard.SetTrackVolume(nTrack, nA);
        END_CASE
    E_SoundCard.WAVETABLE:
        CASE nWhat OF
            CARD_START:
                fbWaveCard.Start();
            SONG_START:
                fbWaveCard.StartSong();
            SONG_STOP:
                fbWaveCard.StopSong();
            SONG_PAUSE:
                fbWaveCard.Pause();
            MENU_VOLUME:
                fbWaveCard.SetMenuVolume(nA);
            KEY_UP:
                fbWaveCard.ReleaseKey(nTrack, nA);
            KEY_DOWN:
                fbWaveCard.PressKey(nTrack, nA, nB);
            BEND:
                fbWaveCard.BendTrack(nTrack, nA);
            INSTRUMENT:
                fbWaveCard.SetTrackInstrument(nTrack, nA);
            TRACK_VOLUME:
                fbWaveCard.SetTrackVolume(nTrack, nA);
            CONTROL:
                fbWaveCard.SetControl(nTrack, nA, nB);
        END_CASE
END_CASE
''', None),
("method", "MakeMusic", '''// ---- the next nPart samples of the card
METHOD PRIVATE MakeMusic
''', '''CASE eCard OF
    E_SoundCard.OPL2:
        fbOplCard.nSamples := nPart;
        fbOplCard();
        ariPart := fbOplCard.ariOut;
        ariPartRight := fbOplCard.ariOut;
    E_SoundCard.WAVETABLE:
        fbWaveCard.nSamples := nPart;
        fbWaveCard();
        ariPart := fbWaveCard.ariOut;
        ariPartRight := fbWaveCard.ariRight;
END_CASE
''', None),
("method", "ChangeSong", '''// ---- the game wants another song
METHOD PRIVATE ChangeSong
VAR
    nNumber : DINT;
    nLump : DINT;
END_VAR
''', '''Tell(SONG_STOP, 0, 0, 0);
nPlaying := nWanted;
xPlaying := FALSE;
xPaused := FALSE;
nNumber := ABS(nWanted);
// The WAD has two versions of the intro: d_introa is for the Yamaha chip
IF (nNumber = GVL_DoomC.MUS_INTRO) AND (eCard = E_SoundCard.OPL2) AND (GVL_Doom.fbSounds.arnSong[GVL_DoomC.MUS_INTROA] >= 0) THEN
    nNumber := GVL_DoomC.MUS_INTROA;
END_IF
nLump := GVL_Doom.fbSounds.arnSong[nNumber];
IF nLump < 0 THEN
    RETURN;
END_IF
pSong := GVL_Doom.fbFiles.W_LumpData(nLump);
nSongSize := GVL_Doom.fbFiles.W_LumpLength(nLump);
IF nSongSize < 16 THEN
    RETURN;
END_IF
IF (pSong[0] <> 16#4D) OR (pSong[1] <> 16#55) OR (pSong[2] <> 16#53) THEN
    RETURN; // it does not start with MUS
END_IF
StartSong();
xPlaying := TRUE;
''', None),
("method", "StartSong", '''// ---- from the beginning
METHOD PRIVATE StartSong
''', '''nPos := BYTE_TO_DINT(pSong[6]) + BYTE_TO_DINT(pSong[7]) * 256;
nWait := 1;
Tell(SONG_START, 0, 0, 0);
''', None),
("method", "SongEnds", '''// ---- again, or was this the only time?
METHOD PRIVATE SongEnds
''', '''IF nPlaying > 0 THEN
    StartSong();
ELSE
    xPlaying := FALSE;
END_IF
''', None),
("method", "NextStep", '''// ---- 1/140 second further in the song
METHOD PRIVATE NextStep
VAR
    nEvent : DINT;
    nTrack : DINT;
    nByte : DINT;
    nValue : DINT;
    xLast : BOOL;
END_VAR
''', '''nWait := nWait - 1;
WHILE nWait <= 0 DO
    // Everything that happens at this moment. The highest bit marks the last one
    xLast := FALSE;
    WHILE NOT xLast DO
        IF nPos >= nSongSize THEN
            SongEnds();
            RETURN;
        END_IF
        nEvent := NextByte();
        xLast := nEvent >= 128;
        nTrack := nEvent MOD 16;
        CASE nEvent / 16 MOD 8 OF
            0:
                nByte := NextByte();
                Tell(KEY_UP, nTrack, nByte MOD 128, 0);
            1:
                nByte := NextByte();
                nValue := -1;
                IF nByte >= 128 THEN
                    nValue := NextByte() MOD 128;
                END_IF
                Tell(KEY_DOWN, nTrack, nByte MOD 128, nValue);
            2:
                nByte := NextByte();
                Tell(BEND, nTrack, nByte - 128, 0);
            3:
                nByte := NextByte();
                IF (nByte = 11) OR ((nByte = 10) AND (eCard = E_SoundCard.WAVETABLE)) THEN
                    Tell(KEY_UP, nTrack, -1, 0); // all keys
                END_IF
            4:
                nByte := NextByte();
                nValue := NextByte();
                IF nByte = 0 THEN
                    Tell(INSTRUMENT, nTrack, nValue MOD 128, 0);
                ELSIF nByte = 3 THEN
                    Tell(TRACK_VOLUME, nTrack, nValue MOD 128, 0);
                ELSE
                    Tell(CONTROL, nTrack, nByte, nValue MOD 128);
                END_IF
        ELSE
            SongEnds(); // the end of the song
            RETURN;
        END_CASE
    END_WHILE
    // The time until the next notes, 7 bits per byte
    nWait := 0;
    REPEAT
        nByte := NextByte();
        nWait := nWait * 128 + nByte MOD 128;
    UNTIL nByte < 128
    END_REPEAT
END_WHILE
''', None),
("method", "NextByte", '''// ---- the next byte of the song
METHOD PRIVATE NextByte : DINT
''', '''NextByte := 0;
IF nPos < nSongSize THEN
    NextByte := BYTE_TO_DINT(pSong[nPos]);
    nPos := nPos + 1;
END_IF
''', "DINT"),
("prg", "PRG_DoomGameMusic", '''// Makes the music of the game, in its own slow task, so that it never holds up a picture.
// The music card is GVL_DoomGame.eSoundCard
PROGRAM PRG_DoomGameMusic
VAR
    fbWaveFile : FB_DoomWaveFile;
    fbSong : FB_DoomSong;
END_VAR
''', '''fbWaveFile(xWanted := GVL_DoomGame.eSoundCard = E_SoundCard.WAVETABLE);
GVL_DoomGameMusic.xSoundFont := fbWaveFile.xThere;
IF fbWaveFile.xMissing AND (GVL_DoomGame.eSoundCard = E_SoundCard.WAVETABLE) THEN
    GVL_DoomGame.eSoundCard := E_SoundCard.OPL2; // no instruments for the wavetable card
END_IF
fbSong(pFont := ADR(fbWaveFile.stSoundFont));
''', None),
("prg", "PRG_DoomGameServer", '''// Play in a browser: http://<address of the PLC>:666
PROGRAM PRG_DoomGameServer
VAR
    fbServer : FB_DoomGameServer;
END_VAR
''', '''fbServer(uiPort := 666);
''', None)
]

# folder in the project tree: the objects in it
FOLDERS = [
("Programs", "PRG_DoomGame PRG_DoomGameServer PRG_DoomGameMusic"),
("Game", "FB_DoomEngine FB_DoomGame FB_DoomTitle FB_DoomFinale FB_DoomCheats FB_DoomSaves FB_DoomThinkers "
    "FB_DoomActions FB_DoomDice FB_DoomSounds FB_DoomClock FB_DoomWad FB_DoomFiles FB_DoomMemory"),
("Level", "FB_DoomLevel FB_DoomThings FB_DoomEnemies FB_DoomWeapons FB_DoomDamage FB_DoomWalk FB_DoomMoves "
    "FB_DoomGeometry FB_DoomSight FB_DoomSpecials FB_DoomDoors FB_DoomFloors FB_DoomLifts FB_DoomCeilings "
    "FB_DoomLights FB_DoomSwitches FB_DoomTeleports"),
("Picture", "FB_DoomScreen FB_DoomRender FB_DoomDraw FB_DoomMap FB_DoomBar FB_DoomHud FB_DoomMenu FB_DoomScore FB_DoomEnding"),
("Music", "FB_DoomSong FB_DoomOplCard FB_DoomOpl FB_DoomWaveCard FB_DoomWaveFile GVL_DoomGameMusic"),
("Web server", "FB_DoomGameServer GVL_DoomGame GVL_DoomGamePage"),
("Data", "GVL_Doom GVL_DoomC GVL_DoomTables GVL_DoomText"),
("Functions", "DoomAngle DoomDiv DoomLump DoomMul DoomRandom DoomSay DoomShr"),
]
PLACE = {}
for folder_name, names in FOLDERS:
    for n in names.split():
        PLACE[n] = folder_name

def child(parent, name):
    for c in parent.get_children(False):
        if c.get_name(False).lower() == name.lower():
            return c
    return None

def is_folder(obj):
    return bool(getattr(obj, "is_folder", False))

def find(parent, name):
    # an object of the application, also when it is in a folder
    for c in parent.get_children(False):
        if is_folder(c):
            c = find(c, name)
            if c is not None:
                return c
        elif c.get_name(False).lower() == name.lower():
            return c
    return None

def parent_of(obj, name):
    # the folder that an object is in, or None when it is not in a folder
    for c in obj.get_children(False):
        if is_folder(c):
            if child(c, name) is not None and not is_folder(child(c, name)):
                return c
            deeper = parent_of(c, name)
            if deeper is not None:
                return deeper
    return None

def folder(name):
    for again in (False, True):
        for c in app.get_children(False):
            if is_folder(c) and c.get_name(False).lower() == name.lower():
                return c
        if not again:
            app.create_folder(name)
    raise Exception("Could not make the folder " + name)

log = []
def say(text):
    log.append(text)
    print(text)

project = se.projects.primary
if project is None:
    raise Exception("Open the DOOM4CODESYS project first.")
app = project.active_application
if app is None:
    raise Exception("The project has no active application.")
out_file = os.path.join(os.path.dirname(project.path), "DOOM_Game_build.txt")

try:
    libs = app.get_library_manager()
    for lib in ("Standard", "SysSocket", "SysFile", "SysMem"):
        if not any(re.match(lib + r"\b", str(x).lstrip("# "), re.I) for x in libs.get_libraries(False)):
            try:
                libs.add_placeholder(lib, lib + ", * (System)")
                say("Added library " + lib)
            except Exception as e:
                say("Could not add the library, please add " + lib + " by hand in the Library Manager: " + str(e))
    for name in ("doomstep_cext", "doomlink_cext"):
        old = find(app, name)
        if old is not None:
            old.remove()
            say("Removed " + name + " of an older version")
    for name, method in (("FB_DoomRender", "Slope"),):
        old = find(app, name)
        old = child(old, method) if old is not None else None
        if old is not None:
            old.remove()
            say("Removed " + name + "." + method + " of an older version")
    fb = None
    for kind, name, decl, body, ret in OBJECTS:
        parent = fb if kind == "method" else app
        obj = child(fb, name) if kind == "method" else find(app, name)
        if obj is None:
            if kind == "dut":
                obj = parent.create_dut(name, se.DutType.Structure)
            elif kind == "enum":
                obj = parent.create_dut(name, se.DutType.Enumeration)
            elif kind == "gvl":
                obj = parent.create_gvl(name)
            elif kind == "fb":
                obj = parent.create_pou(name, se.PouType.FunctionBlock)
            elif kind in ("fun",):
                obj = parent.create_pou(name, se.PouType.Function, None, ret)
            elif kind == "prg":
                obj = parent.create_pou(name, se.PouType.Program)
            else:
                obj = parent.create_method(name, ret)
            if obj is None:
                obj = child(parent, name)
            say("Added " + name)
        else:
            say("Updated " + name)
        obj.textual_declaration.replace(decl)
        if body is not None:
            obj.textual_implementation.replace(body)
        if kind in ("fb", "prg"):
            fb = obj

    # The lists got new names: the new one goes where the old one was
    for name in ("Doom", "DoomC", "DoomTables", "DoomText"):
        old = find(app, name)
        if old is None:
            continue
        place = parent_of(app, name)
        new = child(app, "GVL_" + name)
        if place is not None and new is not None:
            try:
                new.move(place)
            except Exception as e:
                say("Could not move GVL_" + name + " to the folder of " + name + ": " + str(e))
        old.remove()
        say("Replaced " + name + " by GVL_" + name)

    # Everything that is still loose in the application goes to its folder
    names = [name for kind, name, decl, body, ret in OBJECTS if kind != "method"]
    names += [name for name in PLACE if name not in names]
    moved = 0
    for name in names:
        obj = child(app, name)
        if obj is None or is_folder(obj):
            continue
        try:
            obj.move(folder(PLACE.get(name, "Types")))
            moved += 1
        except Exception as e:
            say("Could not move " + name + " to its folder: " + str(e))
    say("Moved to a folder: " + str(moved))

    config = None
    for c in app.get_children(False):
        if hasattr(c, "create_task"):
            config = c
    if child(config, "DoomGameTask") is None:
        task = config.create_task("DoomGameTask")
        if task is None:
            task = child(config, "DoomGameTask")
        task.kind_of_task = se.KindOfTask.Cyclic
        task.interval = "t#4ms"
        task.priority = "20"
        task.pous.add("PRG_DoomGame")
        task.pous.add("PRG_DoomGameServer")
        say("Added DoomGameTask, 4 ms, priority " + str(task.priority))
    if child(config, "DoomGameMusicTask") is None:
        # after everything else: the lowest priority is 31
        lower = min(31, int(str(child(config, "DoomGameTask").priority)) + 10)
        task = config.create_task("DoomGameMusicTask")
        if task is None:
            task = child(config, "DoomGameMusicTask")
        task.kind_of_task = se.KindOfTask.Cyclic
        task.interval = "t#10ms"
        task.priority = str(lower)
        task.pous.add("PRG_DoomGameMusic")
        say("Added DoomGameMusicTask, 10 ms, priority " + str(task.priority))

    for cat in se.system.get_message_categories(True):
        try:
            se.system.clear_messages(cat)
        except Exception:
            pass
    app.build()
    count = 0
    for cat in se.system.get_message_categories(True):
        for m in se.system.get_message_objects(cat):
            sev = str(m.severity)
            if sev in ("FatalError", "Error", "Warning"):
                count += 1
            say(sev + ": " + str(getattr(m, "prefix", "")) + str(getattr(m, "number", "")) + " " + str(m.text) + " | " + str(getattr(m, "object_name", "")) + " " + str(getattr(m, "position_text", getattr(m, "position", ""))))
    say("Finished. Errors and warnings: " + str(count))
except Exception as e:
    say("SCRIPT FAILED: " + str(e))
    raise
finally:
    f = open(out_file, "w")
    f.write("\n".join(log))
    f.close()

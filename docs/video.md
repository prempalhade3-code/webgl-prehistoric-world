# video

52.6 s, 3840 x 2160, 60 fps. shots are staged in the real game and rendered frame by frame at higher settings than live play, so the footage is in-engine capture, not a recording of a play session.

## pipeline

1. `dev/film.js` holds the shots: time of day, weather, actors, camera path. it steps the simulation at a fixed 1/60 s.
2. `tools/video/film.py scout [shot]` saves three small stills per shot for review.
3. `tools/video/film.py render [shot]` renders every frame at 4k from a 2733 x 1537 internal image and pipes it to ffmpeg. about 0.25 s per frame on an m2. it also logs footstep and voice events per shot.
4. `tools/video/film_score_final.py` synthesises the score and mixes it with the game's own sounds, timed from those events.
5. `tools/video/film_cut_final.sh` joins the clips and encodes the 4k master and a 1080p copy.

## shots

| start | shot | content |
|---|---|---|
| 0.0 | x_canopy | flight over the jungle to the volcano |
| 4.4 | x_lake | longnecks wading at dawn |
| 8.8 | x_tall | gorge and waterfall |
| 12.6 | creep | survivor sneaking through ferns |
| 15.6 | giants | herd below the mesas |
| 20.8 | horn | threehorn close-up |
| 23.6 | x_falls | cascades |
| 27.2 | dive | underwater |
| 30.0 | arch | sprint to the stone arch |
| 33.6 | x_storm | predator under lightning |
| 37.4 | stalk | stand-off in the rain |
| 40.8 | roar | roar close-up |
| 43.6 | chase | escape at sunset |
| 48.2 | end | last light |

`film_score.py` and `film_cut.sh` build the first 43.6 s version.

## lessons

- each shot loads a fresh page. teleporting the survivor between shots could leave the rig with invalid transforms.
- wait until the count of live vegetation tiles stops changing before the first frame.
- master to about -14 lufs and check the true peak after aac encoding, which adds up to 2 db.

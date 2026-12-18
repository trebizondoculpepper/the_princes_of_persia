# Audience chamber

Run from the repository root. Each build writes a fresh version under
`out/throne_room/010_set/` with packed Blender and GLB files, texture maps,
and audience, reverse and layout stills. The Blender scene includes lighting.
Use the GLB with environment lighting in a real-time viewer.

```sh
uv run --no-project --python 3.11 --with bpy==4.3.0 --with 'numpy<2' --with pillow python productions/throne_room/model.py
```

The interior measures 6 × 8 metres. In Blender the carpet centre is the
origin, +Z is up and the garden is beyond Y = 4. The divan seat is at
Z = 0.47. The reverse camera approximates a seated eye at (-1.84, 1, 1.37).
The front and roof are open for filming. Add the manuscript border as an
optional screen overlay after rendering. Keep it out of the scene geometry.

The set interprets the [portrait](../../references/locations/audience_chamber/portrait.jpeg)
and [room sheet](../../references/locations/audience_chamber/views.jpeg).
Dimensions and garden layout are artistic estimates. The shot uses a clear
passage to the garden as shown in the room sheet.

## Historical costume leads

The ninth-century Samarra [woman](https://commons.wikimedia.org/wiki/File:Stucco_wall_painting_of_a_woman_from_Samarra,_Iraq,_9th_century_CE._Pergamon_Museum.jpg),
[huntress copy](https://commons.wikimedia.org/wiki/File:Huntress_fresco_%28copy%29,_Samarra,_Jawsaq_al-Khaqani_palace,_9th_century.jpg)
and [dancers photograph](https://commons.wikimedia.org/wiki/File:Dancers_fresco_%28photograph%29,_Samarra,_Jawsaq_al-Khaqani_palace,_9th_century.jpg)
provide period visual comparisons. Their identities and royal status are unconfirmed.

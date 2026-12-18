"""The Inheritance: casting, angles, layered opening and dialogue cuts."""

from typing import ClassVar

from automation.assemble import SIZE, run
from automation.production import Production


class Inheritance(Production):
    hold = 4
    wide = "000_wide"
    cast: ClassVar[dict[str, str]] = {
        "010_old_king": "old_king",
        "020_first_daughter": "red_daughter",
        "030_second_daughter": "blue_daughter",
        "040_third_daughter": "green_daughter",
    }
    cuts: ClassVar[dict[str, tuple[int, int]]] = {
        "010_old_king": (8, 205),
        "020_first_daughter": (9, 188),
        "030_second_daughter": (20, 172),
        "040_third_daughter": (12, 470),
    }

    wide_end = 91

    def references(self, clip, wide=None):
        room = self.art / "locations/audience_chamber"
        if clip == self.wide:
            if wide:
                raise ValueError("Use --wide for portraits only")
            frame = room / "portrait.jpeg"
            actors = self.cast.values()
        else:
            frame = wide or self.approved / "000_wide_still_v003.jpeg"
            actors = [self.cast[clip]]
        return [
            frame,
            room / "views.jpeg",
            *(self.art / "characters" / a / f"{a}_sheet.webp" for a in actors),
        ]

    def guide(self, clip, stage):
        if clip != self.wide:
            return super().guide(clip, stage)
        take = self.takes[clip]
        crop = "crop=216:384:166:504"
        if stage == "reactions":
            take = dict(take, motion="v002", duration=3)
            crop = "crop=432:768:320:244"
        return take, self.approved / "000_wide_still_v003.jpeg", crop

    def picture(self, edit, name, start, end):
        if name == "010_old_king":
            self.opening(edit, start)
            start = self.wide_end
        if name == "020_first_daughter":
            garden = (
                "[1:v]scale=1080:1920,crop=108:636:0:0,"
                "pad=114:644:0:0:color=0xbd985a,"
                "pad=116:646:0:0:color=0x735231[window];"
                "[0:v][window]overlay=0:0,"
            )
            edit.picture(
                self.video(name),
                start,
                end,
                overlay=self.approved / "020_first_daughter_still_v003.jpeg",
                graph=garden,
            )
        else:
            crop = "crop=666:1184:26:18," if name == "030_second_daughter" else ""
            edit.picture(self.video(name), start, end, framing=crop)

    def opening(self, edit, start):
        # Composite only the performed regions, keeping the illuminated frame still.
        wide = self.out / "000_wide"
        opening = edit.work / "opening.mp4"
        layers = (
            "[0:v]scale=768:1376:out_range=tv,format=yuv420p[page];"
            f"[1:v]trim=start_frame={start},setpts=PTS-STARTPTS,scale=216:384,format=yuva420p,"
            "geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':a='255*clip(min(min(X,W-X),min(Y,H-Y))/12,0,1)'[king];"
            "[2:v]fps=30,scale=432:768,format=yuva420p,"
            "geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
            "a='255*clip(min(min(X-12,380-X),min(Y,H-Y))/10,0,1)*if(gt(Y,315),clip((X-60)/15,0,1),1)'[family];"
            "[page][family]overlay=320:244[scene];"
            "[scene][king]overlay=166:504," + edit.hold + "," + SIZE
        )
        run(
            "-loop",
            "1",
            "-framerate",
            "30",
            "-i",
            self.root / "shots/approved/000_wide_still_v003.jpeg",
            "-i",
            self.video(self.wide),
            "-i",
            wide / "000_wide_reactions_v002.mp4",
            "-filter_complex",
            layers,
            "-an",
            "-frames:v",
            str(self.wide_end - start),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            opening,
        )
        edit.parts.append(opening)


film = Inheritance(__file__)
if __name__ == "__main__":
    film.cli()

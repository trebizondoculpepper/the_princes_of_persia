"""A relaxed waist-height pose for the green princess when hands leave frame."""

from mathutils import Quaternion


def rest_hands(rig):
    for side, sign in [("L", 1), ("R", -1)]:

        def rotate(bone, rotation, side=side):
            p = rig.pose.bones[bone + "." + side]
            rest = p.bone.matrix_local.to_quaternion()
            p.rotation_quaternion = rest.inverted() @ rotation @ rest

        rotate(
            "upperarm01",
            Quaternion((1, 0, 0), -0.023 + sign * 0.078)
            @ Quaternion((0, 1, 0), sign * 0.39),
        )
        rotate("lowerarm01", Quaternion((0, 0, 1), -sign * 1.225))
        rotate("wrist", Quaternion((0, 1, 0), sign * 0.085))
        for digit in range(2, 6):

            def axis(i, side=side):
                return rig.data.bones[f"finger{i}-1.{side}"].vector.normalized()

            parallel = Quaternion().slerp(
                axis(digit).rotation_difference(axis(3)), 0.58
            ) @ Quaternion((0, 1, 0), sign * (digit - 3.35) * 0.09)
            for joint, bend in enumerate((0.05, 0.11, 0.06), 1):
                q = Quaternion((0, 0, 1), -sign * bend * (digit - 1) / 4)
                rotate(f"finger{digit}-{joint}", parallel @ q if joint == 1 else q)

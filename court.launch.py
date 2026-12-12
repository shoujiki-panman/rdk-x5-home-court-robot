"""RDK X5 Humble USB graph. No image web server and no recording."""
from pathlib import Path
from ament_index_python.packages import get_package_prefix, get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def include(package, filename, **options):
    path = Path(get_package_share_directory(package))/"launch"/filename
    return IncludeLaunchDescription(PythonLaunchDescriptionSource(str(path)),
                                    launch_arguments=options.items())


def generate_launch_description():
    package = "mono2d_body_detection"
    # The X5 model and tracker configuration are installed together.
    root = Path(get_package_prefix(package))/"lib"/package
    model = "multitask_body_head_face_hand_kps_960x544.hbm"
    if not (root/"config"/model).is_file():
        raise FileNotFoundError(root/"config"/model)
    return LaunchDescription([
        include("hobot_shm", "hobot_shm.launch.py"),
        include("hobot_usb_cam", "hobot_usb_cam.launch.py",
                usb_image_width="640", usb_image_height="480"),
        include("hobot_codec", "hobot_codec_decode.launch.py",
                codec_in_mode="ros", codec_out_mode="shared_mem",
                codec_sub_topic="/image", codec_pub_topic="/hbmem_img"),
        Node(package=package, executable=package, cwd=str(root), output="screen",
             parameters=[{"model_file_name": "config/"+model, "model_type": 0,
                          "track_mode": 1, "ai_msg_pub_topic_name": "/hobot_mono2d_body_detection"}],
             arguments=["--ros-args", "--log-level", "warn"]),
        include("face_landmarks_detection", "face_landmarks_det_node.launch.py",
                ai_msg_sub_topic_name="/hobot_mono2d_body_detection",
                ai_msg_pub_topic_name="/hobot_face_landmarks_detection",
                is_shared_mem_sub="1", dump_render_img="0", log_level="warn"),
    ])

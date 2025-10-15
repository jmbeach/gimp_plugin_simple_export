#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from gi.repository import GLib, GimpUi, Gimp, GObject, Gio
from pathlib import Path
import sys
import logging
from logging.handlers import RotatingFileHandler
import os

import gi
gi.require_version('Gimp', '3.0')
gi.require_version('GimpUi', '3.0')

PLUG_IN_BINARY = "jbeach-plugin-simple-export-jpg"
PROC_NAME = 'jbeach-plug-in-simple-export-jpg'

logger = logging.getLogger('simple_export')

# NOTE: If debugging, set this to INFO
logger.setLevel(logging.CRITICAL)

# NOTE: If debugging, uncomment the following
# handler = RotatingFileHandler(
#     os.path.join(Path(__file__).parent.absolute(), 'log_simple_export.log'), maxBytes=5000, backupCount=5)
# formatter = logging.Formatter(
#     '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
# handler.setFormatter(formatter)
# logger.addHandler(handler)


def get_active_layer_name(image):
    layers = image.get_selected_layers()
    layer = layers[0]
    if not layer:
        return None
    return layer.get_name()


def get_project_folder(image):
    return os.path.dirname(image.get_file().get_path())


class PluginSimpleExport (Gimp.PlugIn):
    # TODO: I could extend this for other types like png
    def do_query_procedures(self):
        return [PROC_NAME]

    def do_set_i18n(self, name):
        return False

    def do_create_procedure(self, name):
        procedure = Gimp.ImageProcedure.new(self, name,
                                            Gimp.PDBProcType.PLUGIN,
                                            self.run, None)

        procedure.set_image_types("*")

        # TODO: I could extend this for other types like png
        procedure.set_menu_label("Simple Export JPG")
        procedure.add_menu_path('<Image>/File/Simple Export/')

        procedure.set_documentation("Exports a JPG with default settings without any dialogs",
                                    ("Exports a JPG with default settings without any dialogs. "
                                     "Uses project directory + name of selected layer to decide where to export. "
                                     "Quality defaults to 100%"),
                                    name)
        procedure.set_attribution("Jared Beach", "Jared Beach", "2025")

        procedure.add_file_argument("file",
                                    "Save location",
                                    ("The folder and filename to save the JPG file to. "
                                     "Defaults to the project directory with + name of the selected layer."),
                                    Gimp.FileChooserAction.SAVE,
                                    False,
                                    None,
                                    GObject.ParamFlags.READWRITE)
        procedure.add_int_argument("quality",
                                   "Quality",
                                   "The JPG quality setting (1-100).",
                                   1, 100, 100,  # min, max, default
                                   GObject.ParamFlags.READWRITE)

        return procedure

    def run(self, procedure, run_mode, image, drawables, config, run_data):
        try:
            logger.info(f'Running simple_jpg_export. [{run_mode=}]')
            if image is None:
                logger.info('Image is None. Exiting')
                error = GLib.Error.new_literal(Gimp.PlugIn.error_quark(),
                                               "The 'Export as JPG' plug-in requires an open image.",
                                               0)
                return procedure.new_return_values(Gimp.PDBStatusType.CALLING_ERROR, error)

            file_destination = config.get_property('file')
            quality_int = config.get_property('quality')

            # This means we're in interactive mode
            if file_destination is None:
                logger.info("Setting file to active layer name")
                layer_name = get_active_layer_name(image)
                project_dir = get_project_folder(image)
                file_name = os.path.join(project_dir, f"{layer_name}.jpg")
                logger.info(
                    f"Active layer. [{layer_name=}] [{file_name=}] [{project_dir=}]")
                file_destination = Gio.file_new_for_path(file_name)

            export_proc = Gimp.get_pdb().lookup_procedure('file-jpeg-export')
            export_config = export_proc.create_config()
            export_config.set_property('image', image)
            export_config.set_property('run-mode', Gimp.RunMode.NONINTERACTIVE)
            export_config.set_property('file', file_destination)
            export_config.set_property('options', None)
            quality_float = quality_int / 100.0
            logger.info(
                f"Config: [{quality_float=}]")
            export_config.set_property('quality', quality_float)

            result = export_proc.run(export_config)
            logger.info(f"Result: {result}")
        except Exception as e:
            logger.warning(f"Unhandled error occurred: [{e=}]", exc_info=True)
            return procedure.new_return_values(Gimp.PDBStatusType.EXECUTION_ERROR,
                                               GLib.Error('Unhandled error occurred'))

        return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, None)


Gimp.main(PluginSimpleExport.__gtype__, sys.argv)

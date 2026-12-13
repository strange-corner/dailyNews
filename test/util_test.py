import unittest
import os

from src.util import shrink_image


class UtilTest(unittest.TestCase):

    def test_shrink_image_is_smaller(self):
        filenames = ("bulgur_quinoa.png", "Student Project House Internet.png")
        for filename in filenames:
            workingDir = "test/testdata"
            shrinked_image = shrink_image(workingDir, filename)

            old_size = os.path.getsize(os.path.join(workingDir, filename))
            new_size = os.path.getsize(os.path.join(workingDir, shrinked_image))

            print("{}: old_size: {}, new_size: {}".format(filename, old_size, new_size))
            self.assertLess(new_size, old_size)

            # clean up
            os.remove(os.path.join(workingDir, shrinked_image))


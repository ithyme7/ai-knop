import unittest
from find_form import find_form
class Form(unittest.TestCase):
    def test_change_prefix_only(self):
        for label in ('Bibliotheek','Collectie','Onderwerpen','Details','Dossier'):
            goal='Open ‘'+label+' 123-42’ in Routeproef Atlas.'
            target='Vind en open '+goal[5:]
            self.assertEqual(find_form(goal),target)
            self.assertEqual(find_form(target),target)
        for bad in (None,'Open app','Open ‘Collectie 123-42’ in an app.','Open ‘Collectie 123-42’ in Routeproef Atlas. daarna tik'):
            with self.assertRaises(ValueError):find_form(bad)
if __name__=='__main__':unittest.main()

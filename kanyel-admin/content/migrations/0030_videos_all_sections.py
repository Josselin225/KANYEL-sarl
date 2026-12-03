# Généralise les vidéos des activités à toutes les sections du site.
# Renommage (et non suppression/recréation) : les vidéos déjà saisies sont conservées.

import django.db.models.deletion
from django.db import migrations, models

import content.validators


class Migration(migrations.Migration):

    dependencies = [
        ('content', '0029_department_videos'),
    ]

    operations = [
        migrations.RenameModel(old_name='DepartmentVideo', new_name='Video'),
        migrations.AlterModelOptions(
            name='video',
            options={'ordering': ['section', 'order', 'id'], 'verbose_name': 'Vidéo', 'verbose_name_plural': 'Vidéos'},
        ),
        migrations.AddField(
            model_name='video',
            name='section',
            field=models.CharField(
                choices=[('home', "Page d'accueil"), ('department', 'Activité'), ('realisation', 'Réalisation'),
                         ('article', 'Actualité'), ('property', 'Bien immobilier')],
                default='department', max_length=20, verbose_name='Section',
            ),
        ),
        migrations.AlterField(
            model_name='video',
            name='department',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='videos', to='content.department', verbose_name='Activité'),
        ),
        migrations.AddField(
            model_name='video',
            name='realisation',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='videos', to='content.realisation', verbose_name='Réalisation'),
        ),
        migrations.AddField(
            model_name='video',
            name='article',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='videos', to='content.article', verbose_name='Actualité'),
        ),
        migrations.AddField(
            model_name='video',
            name='property',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                                    related_name='videos', to='content.property', verbose_name='Bien immobilier'),
        ),
        migrations.AlterField(
            model_name='video',
            name='url',
            field=models.URLField(
                help_text='Ex. https://www.youtube.com/watch?v=XXXXXXXXXXX ou https://youtu.be/XXXXXXXXXXX',
                max_length=300, validators=[content.validators.validate_youtube_url], verbose_name='Lien YouTube',
            ),
        ),
    ]

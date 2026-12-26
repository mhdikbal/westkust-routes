from django.urls import path
from django.urls import re_path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("internal/auth-check/", views.internal_auth_check, name="internal_auth_check"),
    path("", views.index, name="index"),
    path("atlas/", views.index, name="atlas"),
    path("riset/tema/", views.riset_tema, name="riset_tema"),
    path("riset/petunjuk-arsip/", views.riset_petunjuk_arsip, name="riset_petunjuk_arsip"),
    path("riset/jaringan/", views.riset_jaringan, name="riset_jaringan"),
    path("riset/atjeh-dagang/", views.riset_atjeh, name="riset_atjeh"),
    path("riset/kontrak-dagang/", views.riset_kontrak_dagang, name="riset_kontrak_dagang"),
    path("riset/hetpainantractat/", views.riset_het_painan, name="riset_het_painan"),
    path("riset/pemodelan/", views.riset_pemodelan, name="riset_pemodelan"),
    path("riset/letter/pemodelan/", views.riset_letter, name="riset_letter_modeling"),
    path("riset/letter-model/", views.riset_letter, name="riset_letter_model"),
    path("riset/letter/data/", views.letter_corpus_data, name="riset_letter_data"),
    path("riset/letter/", views.riset_letter, name="riset_letter"),
    re_path(r"^riset/bukti/(?P<evidence_id>[A-Za-z0-9_.-]{1,80})/$", views.research_evidence_detail, name="research_evidence_detail"),
    path("riset/pemodelan/panduan/", views.riset_pemodelan_panduan, name="riset_pemodelan_panduan"),
    path("riset/enclave-1682/", views.riset_enclave_1682, name="riset_enclave_1682"),
    path("riset/graf", views.riset_graf_slash_redirect, name="riset_graf_noslash"),
    path("riset/graf/", views.riset_graf_index, name="riset_graf"),
    path("riset/graf/api/config", views.enclosure_config, name="graf_config"),
    path("riset/graf/api/config/", views.enclosure_config, name="graf_config_slash"),
    re_path(
        r"^riset/graf/(?P<asset_path>(?:etnografi\.html|etnografi\.js|styles\.css|app\.js|d3\.min\.js|data/graph_v2_data\.json|data/etnografi_data\.json|data/paleography_queue\.json|data/nagari_soekoe_crosswalk\.json|data/paksi_pesisir_selatan_v1\.geojson|data/banda_sapuluah_v1\.geojson))$",
        views.riset_graf_asset,
        name="riset_graf_asset",
    ),
    path("riset/etnografi", views.riset_etnografi_slash_redirect, name="riset_etnografi_noslash"),
    path("riset/etnografi/", views.riset_etnografi_index, name="riset_etnografi"),
    path("riset/etnografi/api/config", views.enclosure_config, name="etnografi_config"),
    path("riset/etnografi/api/config/", views.enclosure_config, name="etnografi_config_slash"),
    re_path(
        r"^riset/etnografi/(?P<asset_path>(?:styles\.css|etnografi\.js|d3\.min\.js|data/etnografi_data\.json|data/paleography_queue\.json|data/nagari_soekoe_crosswalk\.json))$",
        views.riset_etnografi_asset,
        name="riset_etnografi_asset",
    ),
    path("riset/enclosure/api/config", views.enclosure_config, name="enclosure_config"),
    path("riset/enclosure/api/config/", views.enclosure_config, name="enclosure_config_slash"),
    path("linimasa/", views.linimasa, name="linimasa"),
    path("ports/<slug:slug>/", views.port_detail, name="port_detail"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="map_app/login.html"), name="login"),
    path("accounts/signout/", views.signout_confirm, name="signout_confirm"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
]

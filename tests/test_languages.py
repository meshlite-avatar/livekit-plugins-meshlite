import pytest

from livekit.plugins.meshlite import spoken_language_of


def verdicts(text):
    """What the rule answers while the reply grows, one word at a time."""
    words = text.split(" ")
    return [spoken_language_of(" ".join(words[: end + 1])) for end in range(len(words))]


@pytest.mark.parametrize(
    "text",
    [
        # Spanish, with and without accents
        "Claro que sí. La entrega tarda dos o tres días y el envío es gratis para los pedidos "
        "de más de cincuenta euros.",
        "De acuerdo, tu cita es el martes que viene a las diez de la mañana.",
        "Le recomiendo la habitación doble, que está en la planta de arriba y es muy tranquila.",
        "Me alegra que te guste. ¿Quieres que te envíe un enlace para que lo compres?",
        "Se puede cambiar la fecha de la reserva de la mesa.",
        "La clave de la puerta de la oficina es la de la semana pasada.",
        "Les gusta la zona sur y les cuesta poco: la parada les queda a dos calles.",
        "No creo en la suerte, sino en un plan que nos pone a prueba.",
        "Sí, nos vemos en la entrada de la estación.",
        # Portuguese
        "A entrega leva dois ou três dias e é grátis para pedidos acima de cinquenta euros. "
        "Você também pode trocar o produto.",
        "É um prazer ajudar. Se quiser, eu envio o link para que você compre de novo.",
        "É possível que o técnico só chegue depois do almoço.",
        "Se me disser o número de série, eu verifico se é o modelo novo.",
        "A proposta e valida ate sexta e inclui a instalacao.",
        # Italian
        "La camera che le consiglio è al secondo piano e la colazione è servita dalle sette.",
        "Non è possibile, la camera non è disponibile.",
        "Se le è comodo, le porto il pacco e le lascio la ricevuta.",
        "È vero, il treno per Milano è in ritardo e la coincidenza è a rischio.",
        "La risposta e semplice: il servizio e compreso nel prezzo.",
        # Other languages
        "Der Preis des Zimmers beträgt hundert Euro pro Nacht, und das Frühstück ist inklusive.",
        "Was hast du heute vor? Was in der Rechnung steht, gilt so.",
        "Je pakket is onderweg en je krijgt de code in de mail.",
        "La botiga és oberta de nou a set, de dilluns a dissabte.",
        "配送料金無料、注文確認後三日以内配送予定です。",
    ],
)
def test_other_languages_are_never_taken_for_french_english_or_chinese(text):
    assert set(verdicts(text)) == {None}


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Bonjour, comment puis-je vous aider ?", "fr"),
        ("Non, ce n'est pas possible.", "fr"),
        ("Oui, la livraison est gratuite et le retour est possible.", "fr"),
        ("La chambre est à cent euros la nuit et le petit déjeuner est compris.", "fr"),
        ("Le musée est fermé le lundi, mais la boutique reste ouverte.", "fr"),
        ("La reponse est simple : le service est inclus dans le tarif.", "fr"),
        ("C\u2019est noté, j\u2019envoie la confirmation dans la journée.", "fr"),
        ("Hello, how can I help you today?", "en"),
        ("Which date would you prefer for the appointment?", "en"),
        ("Delivery takes two to three days and it is free for orders over fifty euros.", "en"),
        ("My colleague Andrés will call you back this afternoon.", "en"),
        ("Your reservation is confirmed for the hotel in Łódź.", "en"),
        ("Votre réservation est confirmée pour l'hôtel de Łódź.", "fr"),
        ("Je ne le lui dirai qu’après la fête.", "fr"),
        ("您的订单已经发货了。", "zh-CN"),
        ("好的，没问题。", "zh-CN"),
        ("请打开 MeshLite 控制台，然后点击 Settings。", "zh-CN"),
        ("这首歌的作者是约翰・庞德・奥德威。", "zh-CN"),
    ],
)
def test_plain_french_english_and_chinese_are_recognized(text, expected):
    assert spoken_language_of(text) == expected
    assert set(verdicts(text)) <= {None, expected}


@pytest.mark.parametrize(
    "text",
    [
        "Ouvrez Settings, puis About This Mac. Le numéro de série est affiché dans la fenêtre.",
        "Cliquez Get Started With Us. Le formulaire est court et la réponse arrive demain.",
        "Ouvrez Contact Us, puis Tell Us More. Notre équipe vous répond dans la journée.",
    ],
)
def test_a_foreign_button_name_does_not_switch_the_lips_mid_reply(text):
    assert spoken_language_of(text) == "fr"
    assert set(verdicts(text)) == {None, "fr"}


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Merci beaucoup !",
        "Yes, of course.",
        "OK!",
        "La Rochelle, Le Mans, Les Sables, La Baule.",
        "Hola, bonjour, hello, ciao!",
        "Sure, d'accord, yes, oui, merci, thanks.",
        "Yes, la entrega es gratis para los pedidos de más de cincuenta euros.",
    ],
)
def test_unclear_texts_get_no_answer(text):
    assert spoken_language_of(text) is None

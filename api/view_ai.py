# api/view_ai.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from drf_spectacular.utils import extend_schema, OpenApiExample

from api.serializers.doctor import DoctorMiniSerializer
from api.services.ai_triage import predict_top3_diseases
from api.serializers.ai import (
    SymptomTriageRequestSerializer,
    SymptomTriageResponseSerializer,
)
from api.models.doctor import Doctor   # <-- je te conseille d'importer comme ça
from api.utils.translation import translate_results_if_needed

class SymptomTriageAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["AI"],
        summary="Orientation médicale IA (symptômes → maladies + docteurs)",
        description=(
            "Analyse les symptômes, l'âge et le sexe du patient pour suggérer les 3 maladies les plus probables, "
            "avec la liste des médecins correspondant à chaque spécialité."
            "Le champ 'lang' permet de choisir la langue de la réponse (fr ou en)."

        ),
        request=SymptomTriageRequestSerializer,
        responses={200: SymptomTriageResponseSerializer},
        examples=[
            OpenApiExample(
                "Exemple de requête",
                value={
                    "symptoms": "chest pain, shortness of breath, cough",
                    "sex": "F",
                    "age": 32,
                    "lang": "fr",
                },
                request_only=True,
            ),
            OpenApiExample(
                "Exemple de réponse",
                value={
                    "results": [
                        {
                            "disease": "Pulmonary embolism",
                            "specialty": "Cardiology",
                            "severity": "Severe",
                            "treatment": "Anticoagulants",
                            "at_risk_age": "Adults",
                            "cause": "Blood clot",
                            "confidence": 0.9158,
                            "doctors": [
                                # … objets DoctorMiniSerializer
                            ],
                        }
                    ],
                    "best_confidence": 0.9158,
                },
                response_only=True,
            ),
        ],
    )
    def post(self, request, *args, **kwargs):
        # 1) Valider l'input
        serializer = SymptomTriageRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        symptoms = data["symptoms"]
        age = data["age"]
        sex = data["sex"]
        lang = data.get("lang", "fr")

        # 2) Appeler le modèle IA
        base_results = predict_top3_diseases(
            symptoms=symptoms,
            age=age,
            sex=sex,
            top_k=3,
        )

        enriched_results = []
        for r in base_results:
            specialty = r["specialty"]

            # correspondance avec le champ "specialite" du modèle Doctor
            doctors_qs = Doctor.objects(specialite__iexact=specialty.strip())

            # ⚠️ ICI : on ne sérialise PAS, on laisse le serializer DRF le faire
            doctors_list = list(doctors_qs)

            enriched_results.append(
                {
                    **r,
                    "doctors": doctors_list,
                }
            )
        # 3) Traduction (on le fait juste après enrichissement, voir partie 2)
        translated_results = translate_results_if_needed(enriched_results, lang=lang)


        response_data = {
            "results": translated_results,
            "best_confidence": translated_results[0]["confidence"] if translated_results else 0.0,
        }

        response_serializer = SymptomTriageResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_200_OK)

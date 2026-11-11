% ==========================================
% BASE DE CONOCIMIENTO MÉDICA
% ==========================================

% enfermedad_sintoma(Enfermedad, Sintoma)
enfermedad_sintoma(gripe, fiebre).
enfermedad_sintoma(gripe, tos).
enfermedad_sintoma(gripe, dolor_cabeza).

enfermedad_sintoma(covid19, fiebre).
enfermedad_sintoma(covid19, tos).
enfermedad_sintoma(covid19, perdida_olfato).
enfermedad_sintoma(covid19, dificultad_respiratoria).

enfermedad_sintoma(hipertencion_crisis, dolor_cabeza).
enfermedad_sintoma(hipertencion_crisis, mareo).
enfermedad_sintoma(hipertencion_crisis, presion_alta).

% especialista_recomendado(Enfermedad, Especialidad)
especialista_recomendado(covid19, neumologia).
especialista_recomendado(gripe, medicina_general).
especialista_recomendado(hipertencion_crisis, cardiologia).

% ==========================================
% REGLAS DE REGLAJE Y TRIAJE
% ==========================================

% 1. Clasificación de Triaje por Constantes Vitales
% Unificación y evaluación de reglas numéricas
nivel_triaje(Saturacion, PresionSis, 'Urgencia Roja') :- 
    (Saturacion < 90 ; PresionSis > 180).

nivel_triaje(Saturacion, PresionSis, 'Urgencia Amarilla') :- 
    Saturacion >= 90, Saturacion =< 94 ; (PresionSis >= 140, PresionSis =< 180).

nivel_triaje(Saturacion, PresionSis, 'Urgencia Verde') :- 
    Saturacion > 94, PresionSis < 140.

% 2. Indeterminismo: Diagnóstico Presuntivo según Síntomas Presentes
% Encuentra posibles enfermedades si el paciente presenta AL MENOS un síntoma clave.
posible_diagnostico(ListaSintomasPaciente, Enfermedad) :-
    enfermedad_sintoma(Enfermedad, Sintoma),
    member(Sintoma, ListaSintomasPaciente).
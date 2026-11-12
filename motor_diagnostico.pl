:- encoding(utf8).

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

enfermedad_sintoma(hipertension_crisis, dolor_cabeza).
enfermedad_sintoma(hipertension_crisis, mareo).
enfermedad_sintoma(hipertension_crisis, presion_alta).

% especialista_recomendado(Enfermedad, Especialidad)
especialista_recomendado(covid19, neumologia).
especialista_recomendado(gripe, medicina_general).
especialista_recomendado(hipertension_crisis, cardiologia).

% ==========================================
% REGLAS DE REGLAJE Y TRIAJE
% ==========================================

% 1. Clasificación de Triaje por Constantes Vitales
% Las cláusulas van de mayor a menor gravedad. El corte (!) se ejecuta en
% cuanto se cumple la condición de una cláusula: así Prolog no intenta las
% cláusulas siguientes al hacer backtracking y el paciente recibe UN solo
% nivel (sin el corte, Sat 92 / PA 190 daba Roja y también Amarilla).
% El nivel se asigna DESPUÉS del corte (N = ...) y no en la cabeza: si se
% consulta con el nivel ya dado (p. ej. 85/120 con 'Urgencia Verde'), la
% cláusula Roja hace el corte y luego falla la unificación, de modo que la
% respuesta es false en vez de caer erróneamente en la cláusula Verde.
nivel_triaje(S, P, N) :- (S < 90 ; P > 180), !, N = 'Urgencia Roja'.
nivel_triaje(S, P, N) :- (S =< 94 ; P >= 140), !, N = 'Urgencia Amarilla'.
nivel_triaje(_, _, 'Urgencia Verde').

% 2. Indeterminismo: Diagnóstico Presuntivo según Síntomas Presentes
% Encuentra posibles enfermedades si el paciente presenta AL MENOS un síntoma clave.
posible_diagnostico(ListaSintomasPaciente, Enfermedad) :-
    enfermedad_sintoma(Enfermedad, Sintoma),
    member(Sintoma, ListaSintomasPaciente).

% 3. Diagnóstico con puntaje
% diagnostico_con_puntaje(Sintomas, Enfermedad, N, Total)
%   setof devuelve cada enfermedad posible una sola vez.
%   N     = síntomas del paciente que coinciden con la enfermedad.
%   Total = síntomas totales registrados para la enfermedad.
diagnostico_con_puntaje(Sintomas, Enfermedad, N, Total) :-
    setof(E, posible_diagnostico(Sintomas, E), Enfermedades),
    member(Enfermedad, Enfermedades),
    findall(S, (enfermedad_sintoma(Enfermedad, S), member(S, Sintomas)), Coincidentes),
    length(Coincidentes, N),
    findall(S, enfermedad_sintoma(Enfermedad, S), TodosSintomas),
    length(TodosSintomas, Total).

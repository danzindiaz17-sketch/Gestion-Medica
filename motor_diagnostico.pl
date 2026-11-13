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
% ESPECIALIDADES
% ==========================================

% especialidad(Especialidad)
% Catálogo completo de especialidades a las que se puede derivar.
especialidad(emergencias).
especialidad(medicina_general).
especialidad(neumologia).
especialidad(cardiologia).

% especialidad_por_triaje(NivelTriaje, Especialidad)
% Derivación automática que impone el nivel de triaje.
especialidad_por_triaje('Urgencia Roja', emergencias).

% ==========================================
% REGLAS DE REGLAJE Y TRIAJE
% ==========================================

% 1. Clasificación de Triaje por Constantes Vitales
% nivel_triaje(Edad, Sat, Pres, Temp, FC, FR, Nivel)
% Las cláusulas van de mayor a menor gravedad. El corte (!) se ejecuta en
% cuanto se cumple la condición de una cláusula: así Prolog no intenta las
% cláusulas siguientes al hacer backtracking y el paciente recibe UN solo
% nivel (sin el corte, Sat 92 / PA 190 daba Roja y también Amarilla).
% El nivel se asigna DESPUÉS del corte (N = ... o nivel_ajustado_por_edad/4)
% y no en la cabeza: si se consulta con el nivel ya dado (p. ej. 85/120 con
% 'Urgencia Verde'), la cláusula Roja hace el corte y luego falla la
% unificación, de modo que la respuesta es false en vez de caer erróneamente
% en la cláusula Verde.

% Nivel ROJO: Sat < 90; Presión > 180; Temp >= 40 o Temp < 35;
%              FC > 130 o FC < 40; FR > 30 o FR < 8
nivel_triaje(_E, S, P, T, FC, FR, N) :-
    (   S < 90            % hipoxemia grave
    ;   P > 180           % crisis hipertensiva
    ;   T >= 40           % hiperpirexia
    ;   T < 35            % hipotermia
    ;   FC > 130          % taquicardia grave
    ;   FC < 40           % bradicardia grave
    ;   FR > 30           % taquipnea grave
    ;   FR < 8            % bradipnea grave
    ),
    !,
    N = 'Urgencia Roja'.

% Nivel AMARILLO: Sat 90-94; Presión 140-180; Temp >= 39;
%                 FC > 100 o FC < 50; FR > 20 o FR < 12
% (los valores extremos ya los capturó la cláusula Roja)
nivel_triaje(E, S, P, T, FC, FR, N) :-
    (   S >= 90, S =< 94          % hipoxemia moderada
    ;   P >= 140, P =< 180         % presión elevada
    ;   T >= 39                    % fiebre alta
    ;   FC > 100                   % taquicardia
    ;   FC < 50                    % bradicardia
    ;   FR > 20                    % taquipnea
    ;   FR < 12                    % bradipnea
    ),
    !,
    nivel_ajustado_por_edad(E, T, 'Urgencia Amarilla', N).

% Nivel VERDE: no cumple ningún criterio de los anteriores
nivel_triaje(E, _, _, T, _, _, N) :-
    nivel_ajustado_por_edad(E, T, 'Urgencia Verde', N).

% nivel_ajustado_por_edad(Edad, Temp, NivelBase, Nivel)
% Ajuste por edad: un adulto mayor (>= 65 años) con fiebre (>= 38.5 °C)
% sube un nivel de gravedad (Verde -> Amarilla, Amarilla -> Roja).
nivel_ajustado_por_edad(E, T, 'Urgencia Verde', 'Urgencia Amarilla') :-
    E >= 65, T >= 38.5, !.
nivel_ajustado_por_edad(E, T, 'Urgencia Amarilla', 'Urgencia Roja') :-
    E >= 65, T >= 38.5, !.
nivel_ajustado_por_edad(_, _, Nivel, Nivel).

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

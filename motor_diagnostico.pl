:- encoding(utf8).

% ==========================================
% BASE DE CONOCIMIENTO MÉDICA
% ==========================================

% sintoma_peso(Enfermedad, Sintoma, Peso)
% Cada síntoma aporta un peso a la enfermedad: los síntomas más
% característicos pesan más y los que se comparten con otras enfermedades
% pesan menos. La suma de los pesos de una enfermedad es su puntaje máximo.

% Vías respiratorias altas / cuadro gripal
sintoma_peso(gripe, fiebre, 3).
sintoma_peso(gripe, tos, 2).
sintoma_peso(gripe, dolor_cabeza, 2).
sintoma_peso(gripe, malestar_general, 1).

% Infección respiratoria con pérdida de olfato
sintoma_peso(covid19, fiebre, 2).
sintoma_peso(covid19, tos, 2).
sintoma_peso(covid19, perdida_olfato, 4).
sintoma_peso(covid19, dificultad_respiratoria, 3).

% Infección pulmonar
sintoma_peso(neumonia, fiebre, 2).
sintoma_peso(neumonia, tos, 2).
sintoma_peso(neumonia, dificultad_respiratoria, 3).
sintoma_peso(neumonia, dolor_pecho, 3).

% Obstrucción bronquial
sintoma_peso(asma, tos, 2).
sintoma_peso(asma, dificultad_respiratoria, 4).
sintoma_peso(asma, silbido_al_respirar, 3).

% Inflamación de los bronquios
sintoma_peso(bronquitis, tos, 4).
sintoma_peso(bronquitis, fiebre, 1).
sintoma_peso(bronquitis, silbido_al_respirar, 2).
sintoma_peso(bronquitis, malestar_general, 1).

% Crisis hipertensiva
sintoma_peso(hipertension_crisis, dolor_cabeza, 3).
sintoma_peso(hipertension_crisis, mareo, 2).
sintoma_peso(hipertension_crisis, presion_alta, 4).

% Descontrol de la glucosa
sintoma_peso(diabetes_descompensada, sed_excesiva, 4).
sintoma_peso(diabetes_descompensada, orina_frecuente, 3).
sintoma_peso(diabetes_descompensada, cansancio, 2).
sintoma_peso(diabetes_descompensada, perdida_peso, 2).

% Cefalea primaria
sintoma_peso(migrana, dolor_cabeza, 4).
sintoma_peso(migrana, nausea, 2).
sintoma_peso(migrana, sensibilidad_luz, 3).

% Infección digestiva
sintoma_peso(gastroenteritis, diarrea, 4).
sintoma_peso(gastroenteritis, nausea, 2).
sintoma_peso(gastroenteritis, vomito, 3).
sintoma_peso(gastroenteritis, dolor_abdominal, 2).

% Inflamación de la piel
sintoma_peso(dermatitis, picazon, 4).
sintoma_peso(dermatitis, enrojecimiento_piel, 3).
sintoma_peso(dermatitis, descamacion, 2).

% enfermedad_sintoma(Enfermedad, Sintoma)
% Se deriva de sintoma_peso/3 para no duplicar el conocimiento: las reglas
% que solo necesitan saber QUÉ síntomas tiene una enfermedad siguen igual.
enfermedad_sintoma(Enfermedad, Sintoma) :-
    sintoma_peso(Enfermedad, Sintoma, _).

% especialista_recomendado(Enfermedad, Especialidad)
especialista_recomendado(gripe, medicina_general).
especialista_recomendado(covid19, neumologia).
especialista_recomendado(neumonia, neumologia).
especialista_recomendado(asma, neumologia).
especialista_recomendado(bronquitis, neumologia).
especialista_recomendado(hipertension_crisis, cardiologia).
especialista_recomendado(diabetes_descompensada, endocrinologia).
especialista_recomendado(migrana, neurologia).
especialista_recomendado(gastroenteritis, gastroenterologia).
especialista_recomendado(dermatitis, dermatologia).

% ==========================================
% ESPECIALIDADES
% ==========================================

% especialidad(Especialidad)
% Catálogo completo de especialidades a las que se puede derivar.
especialidad(emergencias).
especialidad(medicina_general).
especialidad(neumologia).
especialidad(cardiologia).
especialidad(endocrinologia).
especialidad(neurologia).
especialidad(gastroenterologia).
especialidad(dermatologia).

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

% 3. Diagnóstico ponderado con porcentaje
% diagnostico_probable(Sintomas, Enfermedad, Porcentaje)
%   Puntaje = suma de los pesos de los síntomas que el paciente SÍ tiene.
%   Total   = suma de los pesos de todos los síntomas de la enfermedad.
%   Porcentaje = round(100 * Puntaje / Total), de modo que 100 % significa
%   que están presentes todos los síntomas de la enfermedad.
%   Se descartan los diagnósticos por debajo del umbral mínimo, para no
%   llenar el reporte con coincidencias de un solo síntoma compartido.
umbral_diagnostico(20).

diagnostico_probable(Sintomas, Enfermedad, Porcentaje) :-
    % setof devuelve cada enfermedad posible UNA sola vez: sin él, cada
    % síntoma coincidente generaría una solución repetida de la enfermedad.
    setof(E, posible_diagnostico(Sintomas, E), Enfermedades),
    member(Enfermedad, Enfermedades),
    peso_presente(Sintomas, Enfermedad, Puntaje),
    peso_total(Enfermedad, Total),
    Total > 0,
    Porcentaje is round(100 * Puntaje / Total),
    umbral_diagnostico(Umbral),
    Porcentaje >= Umbral.

% suma_pesos(ListaPesos, Total)
% Recursión clásica sobre listas; se evita depender de librerías externas.
suma_pesos([], 0).
suma_pesos([Peso|Resto], Total) :-
    suma_pesos(Resto, TotalResto),
    Total is Peso + TotalResto.

% peso_presente(Sintomas, Enfermedad, Puntaje)
% findall recoge SOLO los pesos de los síntomas que el paciente presenta.
peso_presente(Sintomas, Enfermedad, Puntaje) :-
    findall(Peso, (sintoma_peso(Enfermedad, Sintoma, Peso), member(Sintoma, Sintomas)), Pesos),
    suma_pesos(Pesos, Puntaje).

% peso_total(Enfermedad, Total)
peso_total(Enfermedad, Total) :-
    findall(Peso, sintoma_peso(Enfermedad, _, Peso), Pesos),
    suma_pesos(Pesos, Total).

% 4. Explicación del diagnóstico ("¿Por qué?")
% explicacion_diagnostico(Sintomas, Enfermedad, Puntos, Total, Porcentaje,
%                         Presentes, PesosPresentes, Ausentes, PesosAusentes)
% Devuelve por separado los síntomas que coinciden y los que faltan, cada uno
% con su peso, para que la interfaz pueda justificar el porcentaje mostrado.
% Se usan listas paralelas en lugar de pares Sintoma-Peso porque pyswip
% devuelve los términos compuestos como texto y habría que parsearlos.
explicacion_diagnostico(Sintomas, Enfermedad, Puntos, Total, Porcentaje,
                        Presentes, PesosPresentes, Ausentes, PesosAusentes) :-
    % Solo se explica una enfermedad que el paciente realmente pueda tener
    posible_diagnostico(Sintomas, Enfermedad),
    peso_presente(Sintomas, Enfermedad, Puntos),
    peso_total(Enfermedad, Total),
    Total > 0,
    Porcentaje is round(100 * Puntos / Total),
    findall(S, (sintoma_peso(Enfermedad, S, _), member(S, Sintomas)), Presentes),
    findall(P, (sintoma_peso(Enfermedad, S, P), member(S, Sintomas)), PesosPresentes),
    findall(S, (sintoma_peso(Enfermedad, S, _), \+ member(S, Sintomas)), Ausentes),
    findall(P, (sintoma_peso(Enfermedad, S, P), \+ member(S, Sintomas)), PesosAusentes).

% 5. Coherencia de la base de conocimiento
% Toda enfermedad con síntomas debe tener especialista recomendado.
enfermedad_sin_especialista(Enfermedad) :-
    enfermedad_sintoma(Enfermedad, _),
    \+ especialista_recomendado(Enfermedad, _).

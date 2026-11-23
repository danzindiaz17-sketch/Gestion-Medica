:- encoding(utf8).

% Predicados que el lenguaje de reglas (carpeta lenguaje/) amplía en tiempo
% de ejecución. Se declaran dinámicos porque consultar un segundo .pl con
% hechos de estos predicados REEMPLAZARÍA los de este archivo; en cambio,
% puente_prolog.py agrega los hechos del usuario con assertz y los retira
% con retract al recompilar.
:- dynamic sintoma_peso/3.
:- dynamic especialista_recomendado/2.
:- dynamic especialidad/1.
:- dynamic prevalencia/2.
:- dynamic nombre_visible/2.

% ==========================================
% BASE DE CONOCIMIENTO MÉDICA
% ==========================================

% escala_peso(Minimo, Maximo)
% Escala entera de los pesos de sintoma_peso/3. La base usa de 1 a 4; el 5
% queda para síntomas muy característicos. El análisis semántico del
% lenguaje de reglas rechaza los pesos fuera de esta escala.
escala_peso(1, 5).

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

% Infección de vías urinarias
% (sin fiebre ni tos, para no competir con los cuadros respiratorios)
sintoma_peso(infeccion_urinaria, ardor_al_orinar, 4).
sintoma_peso(infeccion_urinaria, orina_frecuente, 2).
sintoma_peso(infeccion_urinaria, orina_turbia, 3).
sintoma_peso(infeccion_urinaria, dolor_abdominal, 1).

% Inflamación de las amígdalas
% (la fiebre pesa poco frente al total, así fiebre + tos no la favorece)
sintoma_peso(amigdalitis, dolor_garganta, 4).
sintoma_peso(amigdalitis, dificultad_para_tragar, 3).
sintoma_peso(amigdalitis, ganglios_inflamados, 2).
sintoma_peso(amigdalitis, fiebre, 2).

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
especialista_recomendado(infeccion_urinaria, urologia).
especialista_recomendado(amigdalitis, otorrinolaringologia).

% prevalencia(Enfermedad, N)
% Qué tan frecuente es la enfermedad: 1 = rara, 2 = común, 3 = muy común.
% Desempata diagnósticos con el mismo porcentaje: ante igual evidencia,
% lo más frecuente es lo más probable (fiebre + tos -> gripe antes que
% bronquitis).
prevalencia(gripe, 3).
prevalencia(covid19, 2).
prevalencia(neumonia, 2).
prevalencia(asma, 2).
prevalencia(bronquitis, 2).
prevalencia(hipertension_crisis, 2).
prevalencia(diabetes_descompensada, 2).
prevalencia(migrana, 2).
prevalencia(gastroenteritis, 3).
prevalencia(dermatitis, 2).
prevalencia(infeccion_urinaria, 2).
prevalencia(amigdalitis, 3).

% prevalencia_de(Enfermedad, N): si falta el hecho, se considera rara (1)
prevalencia_de(Enfermedad, N) :-
    prevalencia(Enfermedad, N), !.
prevalencia_de(_, 1).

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
especialidad(urologia).
especialidad(otorrinolaringologia).

% especialidad_por_triaje(NivelTriaje, Especialidad)
% Derivación automática que impone el nivel de triaje.
especialidad_por_triaje('Urgencia Roja', emergencias).

% ==========================================
% NOMBRES PARA MOSTRAR
% ==========================================

% nombre_visible(Atomo, Texto)
% Los átomos no llevan tildes ni espacios; la interfaz usa este texto para
% mostrarlos (si falta, Python aplica un formato de respaldo).

% Enfermedades
nombre_visible(gripe, 'Gripe').
nombre_visible(covid19, 'Covid-19').
nombre_visible(neumonia, 'Neumonía').
nombre_visible(asma, 'Asma').
nombre_visible(bronquitis, 'Bronquitis').
nombre_visible(hipertension_crisis, 'Crisis hipertensiva').
nombre_visible(diabetes_descompensada, 'Diabetes descompensada').
nombre_visible(migrana, 'Migraña').
nombre_visible(gastroenteritis, 'Gastroenteritis').
nombre_visible(dermatitis, 'Dermatitis').
nombre_visible(infeccion_urinaria, 'Infección urinaria').
nombre_visible(amigdalitis, 'Amigdalitis').

% Especialidades
nombre_visible(emergencias, 'Emergencias').
nombre_visible(medicina_general, 'Medicina general').
nombre_visible(neumologia, 'Neumología').
nombre_visible(cardiologia, 'Cardiología').
nombre_visible(endocrinologia, 'Endocrinología').
nombre_visible(neurologia, 'Neurología').
nombre_visible(gastroenterologia, 'Gastroenterología').
nombre_visible(dermatologia, 'Dermatología').
nombre_visible(urologia, 'Urología').
nombre_visible(otorrinolaringologia, 'Otorrinolaringología').

% Síntomas
nombre_visible(fiebre, 'Fiebre').
nombre_visible(tos, 'Tos').
nombre_visible(dolor_cabeza, 'Dolor de cabeza').
nombre_visible(malestar_general, 'Malestar general').
nombre_visible(perdida_olfato, 'Pérdida de olfato').
nombre_visible(dificultad_respiratoria, 'Dificultad respiratoria').
nombre_visible(dolor_pecho, 'Dolor de pecho').
nombre_visible(silbido_al_respirar, 'Silbido al respirar').
nombre_visible(mareo, 'Mareo').
nombre_visible(presion_alta, 'Presión alta').
nombre_visible(sed_excesiva, 'Sed excesiva').
nombre_visible(orina_frecuente, 'Orina frecuente').
nombre_visible(cansancio, 'Cansancio').
nombre_visible(perdida_peso, 'Pérdida de peso').
nombre_visible(nausea, 'Náusea').
nombre_visible(sensibilidad_luz, 'Sensibilidad a la luz').
nombre_visible(diarrea, 'Diarrea').
nombre_visible(vomito, 'Vómito').
nombre_visible(dolor_abdominal, 'Dolor abdominal').
nombre_visible(picazon, 'Picazón').
nombre_visible(enrojecimiento_piel, 'Enrojecimiento de la piel').
nombre_visible(descamacion, 'Descamación').
nombre_visible(ardor_al_orinar, 'Ardor al orinar').
nombre_visible(orina_turbia, 'Orina turbia').
nombre_visible(dolor_garganta, 'Dolor de garganta').
nombre_visible(dificultad_para_tragar, 'Dificultad para tragar').
nombre_visible(ganglios_inflamados, 'Ganglios inflamados').

% ==========================================
% REGLAS DE TRIAJE
% ==========================================

% Los criterios de cada nivel se declaran como cláusulas con su motivo, para
% que la misma regla sirva para CLASIFICAR (basta que se cumpla uno) y para
% EXPLICAR (findall reúne todos los que se cumplen).
% Los umbrales son los mismos que usa TriajePython en triaje.py.

% criterio_rojo(Sat, Pres, Temp, FC, FR, Motivo)
criterio_rojo(S, _, _, _, _, 'Saturación de O2 < 90 % (hipoxemia grave)') :- S < 90.
criterio_rojo(_, P, _, _, _, 'Presión sistólica > 180 mmHg (crisis hipertensiva)') :- P > 180.
criterio_rojo(_, P, _, _, _, 'Presión sistólica < 90 mmHg (hipotensión)') :- P < 90.
criterio_rojo(_, _, T, _, _, 'Temperatura >= 40 °C (hiperpirexia)') :- T >= 40.
criterio_rojo(_, _, T, _, _, 'Temperatura < 35 °C (hipotermia)') :- T < 35.
criterio_rojo(_, _, _, FC, _, 'Frecuencia cardíaca > 130 lpm (taquicardia grave)') :- FC > 130.
criterio_rojo(_, _, _, FC, _, 'Frecuencia cardíaca < 40 lpm (bradicardia grave)') :- FC < 40.
criterio_rojo(_, _, _, _, FR, 'Frecuencia respiratoria > 30 rpm (taquipnea grave)') :- FR > 30.
criterio_rojo(_, _, _, _, FR, 'Frecuencia respiratoria < 8 rpm (bradipnea grave)') :- FR < 8.

% criterio_amarillo(Sat, Pres, Temp, FC, FR, Motivo)
% (los valores extremos ya los captura criterio_rojo)
criterio_amarillo(S, _, _, _, _, 'Saturación de O2 entre 90 y 94 % (hipoxemia moderada)') :- S >= 90, S =< 94.
criterio_amarillo(_, P, _, _, _, 'Presión sistólica entre 140 y 180 mmHg (presión elevada)') :- P >= 140, P =< 180.
criterio_amarillo(_, _, T, _, _, 'Temperatura >= 38 °C (fiebre)') :- T >= 38.
criterio_amarillo(_, _, _, FC, _, 'Frecuencia cardíaca > 100 lpm (taquicardia)') :- FC > 100.
criterio_amarillo(_, _, _, FC, _, 'Frecuencia cardíaca < 50 lpm (bradicardia)') :- FC < 50.
criterio_amarillo(_, _, _, _, FR, 'Frecuencia respiratoria > 20 rpm (taquipnea)') :- FR > 20.
criterio_amarillo(_, _, _, _, FR, 'Frecuencia respiratoria < 12 rpm (bradipnea)') :- FR < 12.

% nivel_base(Sat, Pres, Temp, FC, FR, Nivel)
% Las cláusulas van de mayor a menor gravedad. El corte (!) se ejecuta en
% cuanto se cumple un criterio: así Prolog no intenta las cláusulas
% siguientes al hacer backtracking y el paciente recibe UN solo nivel (sin
% el corte, Sat 92 / PA 190 daba Roja y también Amarilla).
% El nivel se asigna DESPUÉS del corte (N = ...) y no en la cabeza: si se
% consulta con el nivel ya dado (p. ej. 85/120 con 'Urgencia Verde'), la
% cláusula Roja hace el corte y luego falla la unificación, de modo que la
% respuesta es false en vez de caer erróneamente en la cláusula Verde.
nivel_base(S, P, T, FC, FR, N) :-
    criterio_rojo(S, P, T, FC, FR, _),
    !,
    N = 'Urgencia Roja'.
nivel_base(S, P, T, FC, FR, N) :-
    criterio_amarillo(S, P, T, FC, FR, _),
    !,
    N = 'Urgencia Amarilla'.
nivel_base(_, _, _, _, _, 'Urgencia Verde').

% nivel_triaje(Edad, Sat, Pres, Temp, FC, FR, Nivel)
% Nivel final = nivel por constantes vitales + ajuste por edad.
nivel_triaje(E, S, P, T, FC, FR, N) :-
    nivel_base(S, P, T, FC, FR, Base),
    nivel_ajustado_por_edad(E, T, Base, N).

% ajuste_por_edad(Edad, Temp, Motivo)
% Un adulto mayor (>= 65 años) o un niño menor de 5 años con fiebre
% (>= 38 °C, el mismo umbral de la detección automática) es más vulnerable.
ajuste_por_edad(E, T, 'Adulto mayor (>= 65 años) con fiebre (>= 38 °C): sube un nivel') :-
    E >= 65, T >= 38, !.
ajuste_por_edad(E, T, 'Niño menor de 5 años con fiebre (>= 38 °C): sube un nivel') :-
    E < 5, T >= 38.

% subir_nivel(Nivel, NivelSuperior): Roja ya es el máximo y se mantiene
subir_nivel('Urgencia Verde', 'Urgencia Amarilla').
subir_nivel('Urgencia Amarilla', 'Urgencia Roja').
subir_nivel('Urgencia Roja', 'Urgencia Roja').

% nivel_ajustado_por_edad(Edad, Temp, NivelBase, Nivel)
% Mismo patrón de corte que nivel_base: si el ajuste aplica, no se cae en
% la cláusula que deja el nivel igual.
nivel_ajustado_por_edad(E, T, Base, N) :-
    ajuste_por_edad(E, T, _),
    !,
    subir_nivel(Base, N).
nivel_ajustado_por_edad(_, _, Base, Base).

% triaje_explicado(Edad, Sat, Pres, Temp, FC, FR, Nivel, Base, Motivos, Ajuste)
% Explica el triaje: nivel por constantes (Base), los criterios de ese nivel
% que se cumplen (Motivos), el ajuste por edad (o 'ninguno') y el Nivel final.
triaje_explicado(E, S, P, T, FC, FR, Nivel, Base, Motivos, Ajuste) :-
    nivel_base(S, P, T, FC, FR, Base),
    motivos_de_nivel(Base, S, P, T, FC, FR, Motivos),
    (   ajuste_por_edad(E, T, A)
    ->  Ajuste = A
    ;   Ajuste = ninguno
    ),
    nivel_ajustado_por_edad(E, T, Base, Nivel).

motivos_de_nivel('Urgencia Roja', S, P, T, FC, FR, Motivos) :-
    findall(M, criterio_rojo(S, P, T, FC, FR, M), Motivos).
motivos_de_nivel('Urgencia Amarilla', S, P, T, FC, FR, Motivos) :-
    findall(M, criterio_amarillo(S, P, T, FC, FR, M), Motivos).
motivos_de_nivel('Urgencia Verde', _, _, _, _, _, []).

% ==========================================
% DIAGNÓSTICO
% ==========================================

% 1. Indeterminismo: Diagnóstico Presuntivo según Síntomas Presentes
% Encuentra posibles enfermedades si el paciente presenta AL MENOS un síntoma clave.
posible_diagnostico(ListaSintomasPaciente, Enfermedad) :-
    enfermedad_sintoma(Enfermedad, Sintoma),
    member(Sintoma, ListaSintomasPaciente).

% 2. Diagnóstico ponderado con porcentaje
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

% diagnostico_ranking(Sintomas, Enfermedad, Porcentaje, Prevalencia)
% Agrega la prevalencia para ordenar: mayor porcentaje primero, a igual
% porcentaje la más frecuente y, si sigue el empate, por nombre.
diagnostico_ranking(Sintomas, Enfermedad, Porcentaje, Prevalencia) :-
    diagnostico_probable(Sintomas, Enfermedad, Porcentaje),
    prevalencia_de(Enfermedad, Prevalencia).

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

% 3. Explicación del diagnóstico ("¿Por qué?")
% explicacion_diagnostico(Sintomas, Enfermedad, Puntos, Total, Porcentaje,
%                         Presentes, PesosPresentes, Ausentes, PesosAusentes)
% Devuelve por separado los síntomas que coinciden y los que faltan, cada uno
% con su peso, para que la interfaz pueda justificar el porcentaje mostrado.
% Se usan listas paralelas en lugar de pares Sintoma-Peso porque pyswip
% devuelve los términos compuestos como texto y habría que parsearlos.
explicacion_diagnostico(Sintomas, Enfermedad, Puntos, Total, Porcentaje,
                        Presentes, PesosPresentes, Ausentes, PesosAusentes) :-
    % Solo se explica una enfermedad que el paciente realmente pueda tener.
    % once/1 se queda con la PRIMERA prueba: posible_diagnostico/2 tiene
    % éxito una vez por cada síntoma coincidente, y sin once la misma
    % explicación se repetiría (fiebre + tos con gripe daba 2 soluciones).
    once(posible_diagnostico(Sintomas, Enfermedad)),
    peso_presente(Sintomas, Enfermedad, Puntos),
    peso_total(Enfermedad, Total),
    Total > 0,
    Porcentaje is round(100 * Puntos / Total),
    findall(S, (sintoma_peso(Enfermedad, S, _), member(S, Sintomas)), Presentes),
    findall(P, (sintoma_peso(Enfermedad, S, P), member(S, Sintomas)), PesosPresentes),
    findall(S, (sintoma_peso(Enfermedad, S, _), \+ member(S, Sintomas)), Ausentes),
    findall(P, (sintoma_peso(Enfermedad, S, P), \+ member(S, Sintomas)), PesosAusentes).

% 4. Síntomas no reconocidos
% sintoma_desconocido(Sintomas, S): S está en la lista del paciente pero no
% aparece en ninguna enfermedad de la base (negación por fallo con \+).
sintoma_desconocido(Sintomas, S) :-
    member(S, Sintomas),
    \+ sintoma_peso(_, S, _).

% ==========================================
% COHERENCIA DE LA BASE DE CONOCIMIENTO
% ==========================================

% Toda enfermedad con síntomas debe tener especialista recomendado.
enfermedad_sin_especialista(Enfermedad) :-
    enfermedad_sintoma(Enfermedad, _),
    \+ especialista_recomendado(Enfermedad, _).

% Toda enfermedad debe tener prevalencia declarada.
enfermedad_sin_prevalencia(Enfermedad) :-
    enfermedad_sintoma(Enfermedad, _),
    \+ prevalencia(Enfermedad, _).

% Todo lo que se muestra (enfermedad, síntoma o especialidad) debe tener nombre visible.
elemento_sin_nombre_visible(X) :-
    (   sintoma_peso(X, _, _)
    ;   sintoma_peso(_, X, _)
    ;   especialidad(X)
    ),
    \+ nombre_visible(X, _).

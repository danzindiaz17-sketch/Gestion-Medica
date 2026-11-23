% Pruebas unitarias de motor_diagnostico.pl con plunit.
% Ejecutar desde la raíz del proyecto:
%     swipl -g run_tests -t halt tests/test_motor.plt

:- encoding(utf8).
:- use_module(library(plunit)).
:- use_module(library(lists)).

% La ruta relativa se resuelve desde la carpeta de este archivo (tests/)
:- ensure_loaded('../motor_diagnostico.pl').

% triaje(+Edad, +Sat, +Pres, +Temp, +FC, +FR, -Niveles)
% Todas las soluciones de nivel_triaje/7: cada caso debe dar UNA sola.
triaje(E, S, P, T, FC, FR, Niveles) :-
    findall(N, nivel_triaje(E, S, P, T, FC, FR, N), Niveles).

% Paciente base: 30 años, Sat 98, PAS 120, 36.5 °C, FC 75, FR 16 (Verde)

% ==========================================
:- begin_tests(triaje).
% ==========================================

% --- Saturación de O2: Roja < 90 <= Amarilla <= 94 < Verde
test(sat_89_9_roja)     :- triaje(30, 89.9, 120, 36.5, 75, 16, ['Urgencia Roja']).
test(sat_90_amarilla)   :- triaje(30, 90,   120, 36.5, 75, 16, ['Urgencia Amarilla']).
test(sat_94_amarilla)   :- triaje(30, 94,   120, 36.5, 75, 16, ['Urgencia Amarilla']).
test(sat_95_verde)      :- triaje(30, 95,   120, 36.5, 75, 16, ['Urgencia Verde']).

% --- Presión sistólica: 140 <= Amarilla <= 180 < Roja
test(pas_139_verde)     :- triaje(30, 98, 139, 36.5, 75, 16, ['Urgencia Verde']).
test(pas_140_amarilla)  :- triaje(30, 98, 140, 36.5, 75, 16, ['Urgencia Amarilla']).
test(pas_180_amarilla)  :- triaje(30, 98, 180, 36.5, 75, 16, ['Urgencia Amarilla']).
test(pas_181_roja)      :- triaje(30, 98, 181, 36.5, 75, 16, ['Urgencia Roja']).

% --- Hipotensión: Roja < 90
test(pas_89_hipotension_roja) :- triaje(30, 98, 89, 36.5, 75, 16, ['Urgencia Roja']).
test(pas_90_verde)            :- triaje(30, 98, 90, 36.5, 75, 16, ['Urgencia Verde']).

% --- Fiebre (38) e hiperpirexia (40); hipotermia (< 35)
test(temp_37_9_verde)    :- triaje(30, 98, 120, 37.9, 75, 16, ['Urgencia Verde']).
test(temp_38_amarilla)   :- triaje(30, 98, 120, 38.0, 75, 16, ['Urgencia Amarilla']).
test(temp_39_9_amarilla) :- triaje(30, 98, 120, 39.9, 75, 16, ['Urgencia Amarilla']).
test(temp_40_roja)       :- triaje(30, 98, 120, 40,   75, 16, ['Urgencia Roja']).
test(temp_34_9_roja)     :- triaje(30, 98, 120, 34.9, 75, 16, ['Urgencia Roja']).
test(temp_35_verde)      :- triaje(30, 98, 120, 35,   75, 16, ['Urgencia Verde']).

% --- Ajuste por edad con fiebre
test(edad_64_fiebre_amarilla) :- triaje(64, 98, 120, 38.5, 75, 16, ['Urgencia Amarilla']).
test(edad_65_fiebre_roja)     :- triaje(65, 98, 120, 38.5, 75, 16, ['Urgencia Roja']).
test(edad_5_fiebre_amarilla)  :- triaje(5,  98, 120, 38.5, 75, 16, ['Urgencia Amarilla']).
test(edad_4_fiebre_roja)      :- triaje(4,  98, 120, 38.5, 75, 16, ['Urgencia Roja']).
test(edad_65_sin_fiebre_verde) :- triaje(65, 98, 120, 37.9, 75, 16, ['Urgencia Verde']).

% --- Varios criterios a la vez: sigue siendo una sola solución (la más grave)
test(roja_y_amarilla_una_sola) :- triaje(30, 92, 190, 38.5, 110, 25, ['Urgencia Roja']).

% --- Con el nivel ya dado, un nivel incorrecto falla (no cae en otra cláusula)
test(nivel_incorrecto_falla, [fail]) :- nivel_triaje(30, 85, 120, 36.5, 75, 16, 'Urgencia Verde').

% --- La explicación reúne todos los motivos del nivel base
test(explicacion_adulto_mayor, [true(Motivos-Ajuste-Base-N ==
        ['Temperatura >= 38 °C (fiebre)']
        - 'Adulto mayor (>= 65 años) con fiebre (>= 38 °C): sube un nivel'
        - 'Urgencia Amarilla' - 'Urgencia Roja')]) :-
    triaje_explicado(70, 98, 120, 38.2, 75, 16, N, Base, Motivos, Ajuste).

test(explicacion_tres_motivos_rojos, [true(L == 3)]) :-
    triaje_explicado(30, 85, 190, 36.5, 140, 16, _, 'Urgencia Roja', Motivos, ninguno),
    length(Motivos, L).

:- end_tests(triaje).

% ==========================================
:- begin_tests(diagnostico).
% ==========================================

% diagnostico_probable/3 es un generador (recorre las enfermedades posibles
% con member/2): consultado con la enfermedad ya dada deja un punto de
% elección, por eso esas pruebas se declaran nondet.

test(fiebre_tos_gripe_y_bronquitis_63, [nondet, true(P-Q == 63-63)]) :-
    diagnostico_probable([fiebre, tos], gripe, P),
    diagnostico_probable([fiebre, tos], bronquitis, Q).

test(fiebre_tos_gripe_mas_prevalente, [nondet]) :-
    diagnostico_ranking([fiebre, tos], gripe, 63, PG),
    diagnostico_ranking([fiebre, tos], bronquitis, 63, PB),
    PG > PB.

% setof: cada enfermedad aparece una sola vez aunque coincidan varios síntomas
test(sin_soluciones_repetidas, [true(Es == Unicas)]) :-
    findall(E, diagnostico_probable([fiebre, tos, dolor_cabeza], E, _), Es),
    sort(Es, Unicas).

test(dolor_cabeza_mareo_crisis_hipertensiva, [true(Mejor == hipertension_crisis)]) :-
    findall(P-E, diagnostico_probable([dolor_cabeza, mareo], E, P), Pares),
    max_member(_-Mejor, Pares).

test(dolor_cabeza_mareo_56, [nondet, true(P == 56)]) :-
    diagnostico_probable([dolor_cabeza, mareo], hipertension_crisis, P).

test(umbral_descarta_coincidencias_debiles, [fail]) :-
    % solo tos para amigdalitis: no tiene tos -> no es posible
    diagnostico_probable([tos], amigdalitis, _).

test(sintoma_desconocido, [true(Ds == [dolor_rodilla, xyz])]) :-
    findall(S, sintoma_desconocido([tos, dolor_rodilla, fiebre, xyz], S), Ds).

test(sin_sintomas_desconocidos, [fail]) :-
    sintoma_desconocido([tos, fiebre], _).

test(explicacion_gripe, [true(Pres-PP-Aus == [fiebre, tos]-[3, 2]-[dolor_cabeza, malestar_general])]) :-
    explicacion_diagnostico([fiebre, tos], gripe, 5, 8, 63, Pres, PP, Aus, _).

test(roja_deriva_a_emergencias, [true(E == emergencias)]) :-
    especialidad_por_triaje('Urgencia Roja', E).

test(amarilla_no_deriva_sola, [fail]) :-
    especialidad_por_triaje('Urgencia Amarilla', _).

:- end_tests(diagnostico).

% ==========================================
:- begin_tests(base).
% ==========================================

test(toda_enfermedad_tiene_especialista, [true(Faltan == [])]) :-
    findall(E, enfermedad_sin_especialista(E), L), sort(L, Faltan).

test(toda_enfermedad_tiene_prevalencia, [true(Faltan == [])]) :-
    findall(E, enfermedad_sin_prevalencia(E), L), sort(L, Faltan).

test(todo_tiene_nombre_visible, [true(Faltan == [])]) :-
    findall(X, elemento_sin_nombre_visible(X), L), sort(L, Faltan).

test(todo_peso_en_la_escala, [true(Fuera == [])]) :-
    escala_peso(Min, Max),
    findall(E-S-P, (sintoma_peso(E, S, P), \+ (integer(P), between(Min, Max, P))), Fuera).

test(prevalencia_entre_1_y_3, [true(Fuera == [])]) :-
    findall(E-N, (prevalencia(E, N), \+ between(1, 3, N)), Fuera).

test(especialista_es_una_especialidad, [true(Fuera == [])]) :-
    findall(E-Esp, (especialista_recomendado(E, Esp), \+ especialidad(Esp)), Fuera).

test(doce_enfermedades, [true(N == 12)]) :-
    setof(E, S^P^sintoma_peso(E, S, P), Es), length(Es, N).

:- end_tests(base).

#include "lf_boot.h"
BV f_letter(BV x_c);
BV f_digit(BV x_c);
BV f_ident(BV x_c);
BV f_hex(BV x_c);
BV f_keyword(BV x_w);
BV f_tok(BV x_kind, BV x_src, BV x_start, BV x_end, BV x_line, BV x_next_line);
BV f_scan(BV x_src, BV x_begin, BV x_begin_line);
BV f_advance(BV x_input);
BV f_fail(BV x_input);
BV f_need(BV x_input, BV x_token);
BV f_nameToken(BV x_input);
BV f_skipEnds(BV x_input);
BV f_makeNode(BV x_input, BV x_label, BV x_body);
BV f_listNode(BV x_input, BV x_body);
BV f_truth(BV x_flag);
BV f_typeNode(BV x_input);
BV f_names(BV x_input, BV x_closer, BV x_emptyOK);
BV f_params(BV x_input, BV x_optional);
BV f_power(BV x_op);
BV f_expr(BV x_input, BV x_least);
BV f_singleExpr(BV x_input);
BV f_sequence(BV x_input, BV x_closer, BV x_tupleMode);
BV f_primary(BV x_input);
BV f_fieldsAhead(BV x_s);
BV f_literal(BV x_input);
BV f_postfix(BV x_input);
BV f_patterns(BV x_input, BV x_isExpr);
BV f_parseSelect(BV x_input);
BV f_parseIf(BV x_input, BV x_chain);
BV f_assignment(BV x_input);
BV f_statement(BV x_input);
BV f_parseBlock(BV x_input);
BV f_declarationType(BV x_input, BV x_isRecord);
BV f_parseFn(BV x_input, BV x_mode);
BV f_parseMethods(BV x_input, BV x_prototype);
BV f_parseGraph(BV x_input);
BV f_parsePath(BV x_input, BV x_mode);
BV f_parse(BV x_src);
BV f_intrinsic(BV x_w);
BV f_effectOf(BV x_w);
BV f_indexTree(BV x_tree);
BV f_sibling(BV x_c, BV x_n);
BV f_child(BV x_c, BV x_n, BV x_index);
BV f_atom(BV x_c, BV x_n, BV x_index);
BV f_tag(BV x_c, BV x_n);
BV f_arity(BV x_c, BV x_n);
BV f_position(BV x_c, BV x_n, BV x_w);
BV f_findItem(BV x_c, BV x_n, BV x_w);
BV f_fact(BV x_c, BV x_key);
BV f_save(BV x_c, BV x_key, BV x_value);
BV f_number(BV x_c, BV x_key);
BV f_mark(BV x_c, BV x_key, BV x_n);
BV f_reject(BV x_c, BV x_message);
BV f_enter(BV x_c, BV x_id);
BV f_localKey(BV x_scope, BV x_name);
BV f_lookup(BV x_c, BV x_name);
BV f_bind(BV x_c, BV x_name, BV x_ty, BV x_writable);
BV f_baseType(BV x_t);
BV f_typeArg(BV x_t, BV x_index);
BV f_typeCount(BV x_t);
BV f_appendType(BV x_body, BV x_value);
BV f_applied(BV x_name, BV x_args);
BV f_syntaxType(BV x_c, BV x_node, BV x_trail);
BV f_typeAt(BV x_c, BV x_node, BV x_i);
BV f_compatible(BV x_want, BV x_got);
BV f_requireType(BV x_c, BV x_want, BV x_got);
BV f_requireEffect(BV x_c, BV x_effect);
BV f_recordCall(BV x_c, BV x_target);
BV f_resolveEffects(BV x_c);
BV f_subst(BV x_t, BV x_values);
BV f_unify(BV x_c, BV x_want, BV x_got, BV x_paramsNode, BV x_mapping);
BV f_specialize(BV x_c, BV x_decl, BV x_ty);
BV f_unsignedType(BV x_t);
BV f_fitsUnsigned(BV x_value, BV x_t);
BV f_isRef(BV x_t);
BV f_targetType(BV x_t);
BV f_rootNode(BV x_c, BV x_n);
BV f_binaryType(BV x_c, BV x_n);
BV f_indexType(BV x_c, BV x_n);
BV f_memberType(BV x_c, BV x_n);
BV f_constructed(BV x_c, BV x_decl, BV x_mapping, BV x_emptyOK);
BV f_variantType(BV x_c, BV x_name, BV x_field, BV x_args);
BV f_precedes(BV x_left, BV x_right);
BV f_unmatchedNames(BV x_c, BV x_items, BV x_field, BV x_other, BV x_otherField);
BV f_recordType(BV x_c, BV x_n);
BV f_inferNode(BV x_c, BV x_n, BV x_expected);
BV f_inferInner(BV x_c, BV x_n, BV x_expected);
BV f_ffiType(BV x_t);
BV f_marshalable(BV x_t);
BV f_pyArgs(BV x_c, BV x_args);
BV f_simpleCall(BV x_c, BV x_name, BV x_sig, BV x_args);
BV f_declaredCall(BV x_c, BV x_decl, BV x_args, BV x_receiver);
BV f_callType(BV x_c, BV x_callee, BV x_args);
BV f_closureType(BV x_c, BV x_n, BV x_expected);
BV f_checkPure(BV x_c, BV x_n, BV x_prefix);
BV f_moveKey(BV x_c, BV x_key);
BV f_snapshotMoves(BV x_c);
BV f_parkMoves(BV x_c, BV x_state);
BV f_joinMoves(BV x_c, BV x_state);
BV f_checkMatch(BV x_c, BV x_n, BV x_expr);
BV f_captures(BV x_c, BV x_n, BV x_prefix, BV x_collect);
BV f_assignPart(BV x_c, BV x_target, BV x_value, BV x_field);
BV f_checkSelect(BV x_c, BV x_cases, BV x_fallback);
BV f_checkParallelBody(BV x_c, BV x_n, BV x_nested);
BV f_checkStatement(BV x_c, BV x_n);
BV f_checkBlock(BV x_c, BV x_body);
BV f_pendingError(BV x_c, BV x_message);
BV f_cycleFrom(BV x_c, BV x_edges, BV x_name);
BV f_checkEdges(BV x_c, BV x_n);
BV f_pipelineCall(BV x_c, BV x_n, BV x_args);
BV f_registerList(BV x_c, BV x_index, BV x_prefix, BV x_duplicate);
BV f_checkImpl(BV x_c, BV x_n);
BV f_checkBody(BV x_c, BV x_n);
BV f_checkTree(BV x_c);
BV f_emptyLoans(BV x_params, BV x_returnsRef);
BV f_loanAdd(BV x_l, BV x_name, BV x_owner, BV x_path, BV x_exclusive);
BV f_loanFind(BV x_l, BV x_name);
BV f_segmentEnd(BV x_path, BV x_start);
BV f_overlap(BV x_a, BV x_b);
BV f_placeOf(BV x_c, BV x_l, BV x_n, BV x_resolve);
BV f_loanAccess(BV x_c, BV x_l, BV x_owner, BV x_path, BV x_action);
BV f_inferred(BV x_c, BV x_n);
BV f_origins(BV x_c, BV x_l, BV x_n, BV x_acc, BV x_force);
BV f_loanFilter(BV x_c, BV x_l, BV x_removeName, BV x_prefix, BV x_point);
BV f_registerLoans(BV x_c, BV x_l, BV x_list, BV x_name, BV x_replace, BV x_sequential);
BV f_escapeLoan(BV x_c, BV x_l, BV x_owner);
BV f_loanExpr(BV x_c, BV x_l, BV x_n, BV x_allow, BV x_escape);
BV f_loanStatement(BV x_c, BV x_l, BV x_n);
BV f_loanBlock(BV x_c, BV x_initial, BV x_body);
BV f_loanFunction(BV x_c, BV x_n);
BV f_checkLoans(BV x_c);
BV f_lineOut(BV x_e, BV x_code);
BV f_fresh(BV x_e);
BV f_tempValue(BV x_e, BV x_rhs);
BV f_prepareCells(BV x_e, BV x_n);
BV f_needsCell(BV x_e, BV x_name);
BV f_bindingRead(BV x_e, BV x_name);
BV f_bindingWrite(BV x_e, BV x_name, BV x_value);
BV f_emitObject(BV x_e, BV x_n);
BV f_emitAddress(BV x_e, BV x_n, BV x_mode);
BV f_slot(BV x_e, BV x_name, BV x_value);
BV f_unsupported(BV x_e, BV x_what);
BV f_fieldIndex(BV x_c, BV x_list, BV x_field);
BV f_projection(BV x_e, BV x_obj, BV x_field);
BV f_emitBinary(BV x_e, BV x_n);
BV f_emitGroup(BV x_e, BV x_items, BV x_kind, BV x_fields, BV x_variant);
BV f_emitVariant(BV x_e, BV x_callee, BV x_args);
BV f_concrete(BV x_e, BV x_n);
BV f_instanceName(BV x_e, BV x_decl, BV x_args);
BV f_emitCall(BV x_e, BV x_callee, BV x_args);
BV f_literalC(BV x_word);
BV f_emitValue(BV x_e, BV x_n);
BV f_emitMatch(BV x_e, BV x_n, BV x_expr);
BV f_emitStatement(BV x_e, BV x_n);
BV f_emitBlock(BV x_e, BV x_body);
BV f_emitFunction(BV x_e, BV x_n, BV x_prototype);
BV f_emitProgram(BV x_c);
BV f_main(void);
BV f_letter(BV x_c){
(void)x_c;
const BV v0=x_c; (void)v0;
const BV v1=b_num("65"); (void)v1;
const BV v2=bb(b_cmp(v0,v1)>=0); (void)v2;
BV v3=v2;
if(v2.i){
const BV v4=x_c; (void)v4;
const BV v5=b_num("90"); (void)v5;
const BV v6=bb(b_cmp(v4,v5)<=0); (void)v6;
v3=v6;}
const BV v7=v3; (void)v7;
BV v8=v7;
if(!v7.i){
const BV v9=x_c; (void)v9;
const BV v10=b_num("97"); (void)v10;
const BV v11=bb(b_cmp(v9,v10)>=0); (void)v11;
BV v12=v11;
if(v11.i){
const BV v13=x_c; (void)v13;
const BV v14=b_num("122"); (void)v14;
const BV v15=bb(b_cmp(v13,v14)<=0); (void)v15;
v12=v15;}
const BV v16=v12; (void)v16;
v8=v16;}
const BV v17=v8; (void)v17;
BV v18=v17;
if(!v17.i){
const BV v19=x_c; (void)v19;
const BV v20=b_num("95"); (void)v20;
const BV v21=bb(b_cmp(v19,v20)==0); (void)v21;
v18=v21;}
const BV v22=v18; (void)v22;
BV v23=v22;
if(!v22.i){
const BV v24=x_c; (void)v24;
const BV v25=b_num("128"); (void)v25;
const BV v26=bb(b_cmp(v24,v25)>=0); (void)v26;
v23=v26;}
const BV v27=v23; (void)v27;
return v27;
return bi(0);}
BV f_digit(BV x_c){
(void)x_c;
const BV v28=x_c; (void)v28;
const BV v29=b_num("48"); (void)v29;
const BV v30=bb(b_cmp(v28,v29)>=0); (void)v30;
BV v31=v30;
if(v30.i){
const BV v32=x_c; (void)v32;
const BV v33=b_num("57"); (void)v33;
const BV v34=bb(b_cmp(v32,v33)<=0); (void)v34;
v31=v34;}
const BV v35=v31; (void)v35;
return v35;
return bi(0);}
BV f_ident(BV x_c){
(void)x_c;
const BV v36=x_c; (void)v36;
const BV v37=f_letter(v36); (void)v37;
BV v38=v37;
if(!v37.i){
const BV v39=x_c; (void)v39;
const BV v40=f_digit(v39); (void)v40;
v38=v40;}
const BV v41=v38; (void)v41;
return v41;
return bi(0);}
BV f_hex(BV x_c){
(void)x_c;
const BV v42=x_c; (void)v42;
const BV v43=f_digit(v42); (void)v43;
BV v44=v43;
if(!v43.i){
const BV v45=x_c; (void)v45;
const BV v46=b_num("65"); (void)v46;
const BV v47=bb(b_cmp(v45,v46)>=0); (void)v47;
BV v48=v47;
if(v47.i){
const BV v49=x_c; (void)v49;
const BV v50=b_num("70"); (void)v50;
const BV v51=bb(b_cmp(v49,v50)<=0); (void)v51;
v48=v51;}
const BV v52=v48; (void)v52;
v44=v52;}
const BV v53=v44; (void)v53;
BV v54=v53;
if(!v53.i){
const BV v55=x_c; (void)v55;
const BV v56=b_num("97"); (void)v56;
const BV v57=bb(b_cmp(v55,v56)>=0); (void)v57;
BV v58=v57;
if(v57.i){
const BV v59=x_c; (void)v59;
const BV v60=b_num("102"); (void)v60;
const BV v61=bb(b_cmp(v59,v60)<=0); (void)v61;
v58=v61;}
const BV v62=v58; (void)v62;
v54=v62;}
const BV v63=v54; (void)v63;
return v63;
return bi(0);}
BV f_keyword(BV x_w){
(void)x_w;
const BV v64=x_w; (void)v64;
const BV v65=bt("fn"); (void)v65;
const BV v66=bb(b_cmp(v64,v65)==0); (void)v66;
BV v67=v66;
if(!v66.i){
const BV v68=x_w; (void)v68;
const BV v69=bt("let"); (void)v69;
const BV v70=bb(b_cmp(v68,v69)==0); (void)v70;
v67=v70;}
const BV v71=v67; (void)v71;
BV v72=v71;
if(!v71.i){
const BV v73=x_w; (void)v73;
const BV v74=bt("const"); (void)v74;
const BV v75=bb(b_cmp(v73,v74)==0); (void)v75;
v72=v75;}
const BV v76=v72; (void)v76;
BV v77=v76;
if(!v76.i){
const BV v78=x_w; (void)v78;
const BV v79=bt("var"); (void)v79;
const BV v80=bb(b_cmp(v78,v79)==0); (void)v80;
v77=v80;}
const BV v81=v77; (void)v81;
BV v82=v81;
if(!v81.i){
const BV v83=x_w; (void)v83;
const BV v84=bt("mut"); (void)v84;
const BV v85=bb(b_cmp(v83,v84)==0); (void)v85;
v82=v85;}
const BV v86=v82; (void)v86;
BV v87=v86;
if(!v86.i){
const BV v88=x_w; (void)v88;
const BV v89=bt("if"); (void)v89;
const BV v90=bb(b_cmp(v88,v89)==0); (void)v90;
v87=v90;}
const BV v91=v87; (void)v91;
if(v91.i){
const BV v92=bb(1); (void)v92;
return v92;
}
const BV v93=x_w; (void)v93;
const BV v94=bt("elif"); (void)v94;
const BV v95=bb(b_cmp(v93,v94)==0); (void)v95;
BV v96=v95;
if(!v95.i){
const BV v97=x_w; (void)v97;
const BV v98=bt("else"); (void)v98;
const BV v99=bb(b_cmp(v97,v98)==0); (void)v99;
v96=v99;}
const BV v100=v96; (void)v100;
BV v101=v100;
if(!v100.i){
const BV v102=x_w; (void)v102;
const BV v103=bt("while"); (void)v103;
const BV v104=bb(b_cmp(v102,v103)==0); (void)v104;
v101=v104;}
const BV v105=v101; (void)v105;
BV v106=v105;
if(!v105.i){
const BV v107=x_w; (void)v107;
const BV v108=bt("do"); (void)v108;
const BV v109=bb(b_cmp(v107,v108)==0); (void)v109;
v106=v109;}
const BV v110=v106; (void)v110;
BV v111=v110;
if(!v110.i){
const BV v112=x_w; (void)v112;
const BV v113=bt("for"); (void)v113;
const BV v114=bb(b_cmp(v112,v113)==0); (void)v114;
v111=v114;}
const BV v115=v111; (void)v115;
BV v116=v115;
if(!v115.i){
const BV v117=x_w; (void)v117;
const BV v118=bt("in"); (void)v118;
const BV v119=bb(b_cmp(v117,v118)==0); (void)v119;
v116=v119;}
const BV v120=v116; (void)v120;
if(v120.i){
const BV v121=bb(1); (void)v121;
return v121;
}
const BV v122=x_w; (void)v122;
const BV v123=bt("return"); (void)v123;
const BV v124=bb(b_cmp(v122,v123)==0); (void)v124;
BV v125=v124;
if(!v124.i){
const BV v126=x_w; (void)v126;
const BV v127=bt("true"); (void)v127;
const BV v128=bb(b_cmp(v126,v127)==0); (void)v128;
v125=v128;}
const BV v129=v125; (void)v129;
BV v130=v129;
if(!v129.i){
const BV v131=x_w; (void)v131;
const BV v132=bt("false"); (void)v132;
const BV v133=bb(b_cmp(v131,v132)==0); (void)v133;
v130=v133;}
const BV v134=v130; (void)v134;
BV v135=v134;
if(!v134.i){
const BV v136=x_w; (void)v136;
const BV v137=bt("spawn"); (void)v137;
const BV v138=bb(b_cmp(v136,v137)==0); (void)v138;
v135=v138;}
const BV v139=v135; (void)v139;
BV v140=v139;
if(!v139.i){
const BV v141=x_w; (void)v141;
const BV v142=bt("break"); (void)v142;
const BV v143=bb(b_cmp(v141,v142)==0); (void)v143;
v140=v143;}
const BV v144=v140; (void)v144;
BV v145=v144;
if(!v144.i){
const BV v146=x_w; (void)v146;
const BV v147=bt("continue"); (void)v147;
const BV v148=bb(b_cmp(v146,v147)==0); (void)v148;
v145=v148;}
const BV v149=v145; (void)v149;
if(v149.i){
const BV v150=bb(1); (void)v150;
return v150;
}
const BV v151=x_w; (void)v151;
const BV v152=bt("module"); (void)v152;
const BV v153=bb(b_cmp(v151,v152)==0); (void)v153;
BV v154=v153;
if(!v153.i){
const BV v155=x_w; (void)v155;
const BV v156=bt("import"); (void)v156;
const BV v157=bb(b_cmp(v155,v156)==0); (void)v157;
v154=v157;}
const BV v158=v154; (void)v158;
BV v159=v158;
if(!v158.i){
const BV v160=x_w; (void)v160;
const BV v161=bt("py_import"); (void)v161;
const BV v162=bb(b_cmp(v160,v161)==0); (void)v162;
v159=v162;}
const BV v163=v159; (void)v163;
BV v164=v163;
if(!v163.i){
const BV v165=x_w; (void)v165;
const BV v166=bt("as"); (void)v166;
const BV v167=bb(b_cmp(v165,v166)==0); (void)v167;
v164=v167;}
const BV v168=v164; (void)v168;
BV v169=v168;
if(!v168.i){
const BV v170=x_w; (void)v170;
const BV v171=bt("record"); (void)v171;
const BV v172=bb(b_cmp(v170,v171)==0); (void)v172;
v169=v172;}
const BV v173=v169; (void)v173;
BV v174=v173;
if(!v173.i){
const BV v175=x_w; (void)v175;
const BV v176=bt("enum"); (void)v176;
const BV v177=bb(b_cmp(v175,v176)==0); (void)v177;
v174=v177;}
const BV v178=v174; (void)v178;
if(v178.i){
const BV v179=bb(1); (void)v179;
return v179;
}
const BV v180=x_w; (void)v180;
const BV v181=bt("interface"); (void)v181;
const BV v182=bb(b_cmp(v180,v181)==0); (void)v182;
BV v183=v182;
if(!v182.i){
const BV v184=x_w; (void)v184;
const BV v185=bt("impl"); (void)v185;
const BV v186=bb(b_cmp(v184,v185)==0); (void)v186;
v183=v186;}
const BV v187=v183; (void)v187;
BV v188=v187;
if(!v187.i){
const BV v189=x_w; (void)v189;
const BV v190=bt("match"); (void)v190;
const BV v191=bb(b_cmp(v189,v190)==0); (void)v191;
v188=v191;}
const BV v192=v188; (void)v192;
BV v193=v192;
if(!v192.i){
const BV v194=x_w; (void)v194;
const BV v195=bt("defer"); (void)v195;
const BV v196=bb(b_cmp(v194,v195)==0); (void)v196;
v193=v196;}
const BV v197=v193; (void)v197;
BV v198=v197;
if(!v197.i){
const BV v199=x_w; (void)v199;
const BV v200=bt("channel"); (void)v200;
const BV v201=bb(b_cmp(v199,v200)==0); (void)v201;
v198=v201;}
const BV v202=v198; (void)v202;
BV v203=v202;
if(!v202.i){
const BV v204=x_w; (void)v204;
const BV v205=bt("send"); (void)v205;
const BV v206=bb(b_cmp(v204,v205)==0); (void)v206;
v203=v206;}
const BV v207=v203; (void)v207;
if(v207.i){
const BV v208=bb(1); (void)v208;
return v208;
}
const BV v209=x_w; (void)v209;
const BV v210=bt("recv"); (void)v210;
const BV v211=bb(b_cmp(v209,v210)==0); (void)v211;
BV v212=v211;
if(!v211.i){
const BV v213=x_w; (void)v213;
const BV v214=bt("select"); (void)v214;
const BV v215=bb(b_cmp(v213,v214)==0); (void)v215;
v212=v215;}
const BV v216=v212; (void)v216;
BV v217=v216;
if(!v216.i){
const BV v218=x_w; (void)v218;
const BV v219=bt("case"); (void)v219;
const BV v220=bb(b_cmp(v218,v219)==0); (void)v220;
v217=v220;}
const BV v221=v217; (void)v221;
BV v222=v221;
if(!v221.i){
const BV v223=x_w; (void)v223;
const BV v224=bt("default"); (void)v224;
const BV v225=bb(b_cmp(v223,v224)==0); (void)v225;
v222=v225;}
const BV v226=v222; (void)v226;
BV v227=v226;
if(!v226.i){
const BV v228=x_w; (void)v228;
const BV v229=bt("try"); (void)v229;
const BV v230=bb(b_cmp(v228,v229)==0); (void)v230;
v227=v230;}
const BV v231=v227; (void)v231;
BV v232=v231;
if(!v231.i){
const BV v233=x_w; (void)v233;
const BV v234=bt("catch"); (void)v234;
const BV v235=bb(b_cmp(v233,v234)==0); (void)v235;
v232=v235;}
const BV v236=v232; (void)v236;
if(v236.i){
const BV v237=bb(1); (void)v237;
return v237;
}
const BV v238=x_w; (void)v238;
const BV v239=bt("unsafe"); (void)v239;
const BV v240=bb(b_cmp(v238,v239)==0); (void)v240;
BV v241=v240;
if(!v240.i){
const BV v242=x_w; (void)v242;
const BV v243=bt("async"); (void)v243;
const BV v244=bb(b_cmp(v242,v243)==0); (void)v244;
v241=v244;}
const BV v245=v241; (void)v245;
BV v246=v245;
if(!v245.i){
const BV v247=x_w; (void)v247;
const BV v248=bt("await"); (void)v248;
const BV v249=bb(b_cmp(v247,v248)==0); (void)v249;
v246=v249;}
const BV v250=v246; (void)v250;
BV v251=v250;
if(!v250.i){
const BV v252=x_w; (void)v252;
const BV v253=bt("effects"); (void)v253;
const BV v254=bb(b_cmp(v252,v253)==0); (void)v254;
v251=v254;}
const BV v255=v251; (void)v255;
BV v256=v255;
if(!v255.i){
const BV v257=x_w; (void)v257;
const BV v258=bt("stage"); (void)v258;
const BV v259=bb(b_cmp(v257,v258)==0); (void)v259;
v256=v259;}
const BV v260=v256; (void)v260;
BV v261=v260;
if(!v260.i){
const BV v262=x_w; (void)v262;
const BV v263=bt("pipeline"); (void)v263;
const BV v264=bb(b_cmp(v262,v263)==0); (void)v264;
v261=v264;}
const BV v265=v261; (void)v265;
if(v265.i){
const BV v266=bb(1); (void)v266;
return v266;
}
const BV v267=x_w; (void)v267;
const BV v268=bt("capacity"); (void)v268;
const BV v269=bb(b_cmp(v267,v268)==0); (void)v269;
BV v270=v269;
if(!v269.i){
const BV v271=x_w; (void)v271;
const BV v272=bt("policy"); (void)v272;
const BV v273=bb(b_cmp(v271,v272)==0); (void)v273;
v270=v273;}
const BV v274=v270; (void)v274;
BV v275=v274;
if(!v274.i){
const BV v276=x_w; (void)v276;
const BV v277=bt("bounded"); (void)v277;
const BV v278=bb(b_cmp(v276,v277)==0); (void)v278;
v275=v278;}
const BV v279=v275; (void)v279;
BV v280=v279;
if(!v279.i){
const BV v281=x_w; (void)v281;
const BV v282=bt("deterministic"); (void)v282;
const BV v283=bb(b_cmp(v281,v282)==0); (void)v283;
v280=v283;}
const BV v284=v280; (void)v284;
BV v285=v284;
if(!v284.i){
const BV v286=x_w; (void)v286;
const BV v287=bt("feedback"); (void)v287;
const BV v288=bb(b_cmp(v286,v287)==0); (void)v288;
v285=v288;}
const BV v289=v285; (void)v289;
BV v290=v289;
if(!v289.i){
const BV v291=x_w; (void)v291;
const BV v292=bt("pub"); (void)v292;
const BV v293=bb(b_cmp(v291,v292)==0); (void)v293;
v290=v293;}
const BV v294=v290; (void)v294;
if(v294.i){
const BV v295=bb(1); (void)v295;
return v295;
}
const BV v296=x_w; (void)v296;
const BV v297=bt("extern"); (void)v297;
const BV v298=bb(b_cmp(v296,v297)==0); (void)v298;
BV v299=v298;
if(!v298.i){
const BV v300=x_w; (void)v300;
const BV v301=bt("type"); (void)v301;
const BV v302=bb(b_cmp(v300,v301)==0); (void)v302;
v299=v302;}
const BV v303=v299; (void)v303;
BV v304=v303;
if(!v303.i){
const BV v305=x_w; (void)v305;
const BV v306=bt("where"); (void)v306;
const BV v307=bb(b_cmp(v305,v306)==0); (void)v307;
v304=v307;}
const BV v308=v304; (void)v308;
BV v309=v308;
if(!v308.i){
const BV v310=x_w; (void)v310;
const BV v311=bt("trait"); (void)v311;
const BV v312=bb(b_cmp(v310,v311)==0); (void)v312;
v309=v312;}
const BV v313=v309; (void)v313;
BV v314=v313;
if(!v313.i){
const BV v315=x_w; (void)v315;
const BV v316=bt("move"); (void)v316;
const BV v317=bb(b_cmp(v315,v316)==0); (void)v317;
v314=v317;}
const BV v318=v314; (void)v318;
BV v319=v318;
if(!v318.i){
const BV v320=x_w; (void)v320;
const BV v321=bt("comptime"); (void)v321;
const BV v322=bb(b_cmp(v320,v321)==0); (void)v322;
v319=v322;}
const BV v323=v319; (void)v323;
if(v323.i){
const BV v324=bb(1); (void)v324;
return v324;
}
const BV v325=bb(0); (void)v325;
return v325;
return bi(0);}
BV f_tok(BV x_kind, BV x_src, BV x_start, BV x_end, BV x_line, BV x_next_line){
(void)x_kind;
(void)x_src;
(void)x_start;
(void)x_end;
(void)x_line;
(void)x_next_line;
BV v326=b_group(B_RECORD,5);
const BV v327=x_kind; (void)v327;
v326.items[0]=v327;
const BV v328=x_src; (void)v328;
const BV v329=x_start; (void)v329;
const BV v330=x_end; (void)v330;
const BV v331=b_text_slice(v328, v329, v330); (void)v331;
v326.items[1]=v331;
const BV v332=x_end; (void)v332;
v326.items[2]=v332;
const BV v333=x_line; (void)v333;
v326.items[3]=v333;
const BV v334=x_next_line; (void)v334;
v326.items[4]=v334;
const BV v335=v326; (void)v335;
return v335;
return bi(0);}
BV f_scan(BV x_src, BV x_begin, BV x_begin_line){
(void)x_src;
(void)x_begin;
(void)x_begin_line;
const BV v336=x_src; (void)v336;
const BV v337=b_text_len(v336); (void)v337;
BV x_n=v337; (void)x_n;
const BV v338=x_begin; (void)v338;
BV x_i=v338; (void)x_i;
const BV v339=x_begin_line; (void)v339;
BV x_line=v339; (void)x_line;
for(;;){
const BV v340=x_i; (void)v340;
const BV v341=x_n; (void)v341;
const BV v342=bb(b_cmp(v340,v341)<0); (void)v342;
if(!v342.i)break;
const BV v343=x_src; (void)v343;
const BV v344=x_i; (void)v344;
const BV v345=b_text_byte_at(v343, v344); (void)v345;
BV x_c=v345; (void)x_c;
const BV v346=x_src; (void)v346;
const BV v347=x_i; (void)v347;
const BV v348=b_num("1"); (void)v348;
const BV v349=bi((int32_t)((uint32_t)v347.i+(uint32_t)v348.i)); (void)v349;
const BV v350=b_text_byte_at(v346, v349); (void)v350;
BV x_d=v350; (void)x_d;
const BV v351=x_c; (void)v351;
const BV v352=b_num("32"); (void)v352;
const BV v353=bb(b_cmp(v351,v352)==0); (void)v353;
BV v354=v353;
if(!v353.i){
const BV v355=x_c; (void)v355;
const BV v356=b_num("9"); (void)v356;
const BV v357=bb(b_cmp(v355,v356)==0); (void)v357;
v354=v357;}
const BV v358=v354; (void)v358;
BV v359=v358;
if(!v358.i){
const BV v360=x_c; (void)v360;
const BV v361=b_num("13"); (void)v361;
const BV v362=bb(b_cmp(v360,v361)==0); (void)v362;
v359=v362;}
const BV v363=v359; (void)v363;
if(v363.i){
const BV v364=x_i; (void)v364;
const BV v365=b_num("1"); (void)v365;
const BV v366=bi((int32_t)((uint32_t)v364.i+(uint32_t)v365.i)); (void)v366;
x_i=v366;
}else{
const BV v367=x_c; (void)v367;
const BV v368=b_num("10"); (void)v368;
const BV v369=bb(b_cmp(v367,v368)==0); (void)v369;
if(v369.i){
const BV v370=b_num("6"); (void)v370;
const BV v371=x_src; (void)v371;
const BV v372=x_i; (void)v372;
const BV v373=x_i; (void)v373;
const BV v374=b_num("1"); (void)v374;
const BV v375=bi((int32_t)((uint32_t)v373.i+(uint32_t)v374.i)); (void)v375;
const BV v376=x_line; (void)v376;
const BV v377=x_line; (void)v377;
const BV v378=b_num("1"); (void)v378;
const BV v379=bi((int32_t)((uint32_t)v377.i+(uint32_t)v378.i)); (void)v379;
const BV v380=f_tok(v370, v371, v372, v375, v376, v379); (void)v380;
return v380;
}else{
const BV v381=x_c; (void)v381;
const BV v382=b_num("47"); (void)v382;
const BV v383=bb(b_cmp(v381,v382)==0); (void)v383;
BV v384=v383;
if(v383.i){
const BV v385=x_d; (void)v385;
const BV v386=b_num("47"); (void)v386;
const BV v387=bb(b_cmp(v385,v386)==0); (void)v387;
v384=v387;}
const BV v388=v384; (void)v388;
if(v388.i){
const BV v389=x_i; (void)v389;
const BV v390=b_num("2"); (void)v390;
const BV v391=bi((int32_t)((uint32_t)v389.i+(uint32_t)v390.i)); (void)v391;
x_i=v391;
for(;;){
const BV v392=x_i; (void)v392;
const BV v393=x_n; (void)v393;
const BV v394=bb(b_cmp(v392,v393)<0); (void)v394;
BV v395=v394;
if(v394.i){
const BV v396=x_src; (void)v396;
const BV v397=x_i; (void)v397;
const BV v398=b_text_byte_at(v396, v397); (void)v398;
const BV v399=b_num("10"); (void)v399;
const BV v400=bb(b_cmp(v398,v399)!=0); (void)v400;
v395=v400;}
const BV v401=v395; (void)v401;
if(!v401.i)break;
const BV v402=x_i; (void)v402;
const BV v403=b_num("1"); (void)v403;
const BV v404=bi((int32_t)((uint32_t)v402.i+(uint32_t)v403.i)); (void)v404;
x_i=v404;
}
}else{
const BV v405=x_c; (void)v405;
const BV v406=b_num("47"); (void)v406;
const BV v407=bb(b_cmp(v405,v406)==0); (void)v407;
BV v408=v407;
if(v407.i){
const BV v409=x_d; (void)v409;
const BV v410=b_num("42"); (void)v410;
const BV v411=bb(b_cmp(v409,v410)==0); (void)v411;
v408=v411;}
const BV v412=v408; (void)v412;
if(v412.i){
const BV v413=x_line; (void)v413;
BV x_opened=v413; (void)x_opened;
const BV v414=x_i; (void)v414;
const BV v415=b_num("2"); (void)v415;
const BV v416=bi((int32_t)((uint32_t)v414.i+(uint32_t)v415.i)); (void)v416;
x_i=v416;
for(;;){
const BV v417=x_i; (void)v417;
const BV v418=x_n; (void)v418;
const BV v419=bb(b_cmp(v417,v418)<0); (void)v419;
BV v420=v419;
if(v419.i){
const BV v421=x_src; (void)v421;
const BV v422=x_i; (void)v422;
const BV v423=b_text_byte_at(v421, v422); (void)v423;
const BV v424=b_num("42"); (void)v424;
const BV v425=bb(b_cmp(v423,v424)==0); (void)v425;
BV v426=v425;
if(v425.i){
const BV v427=x_src; (void)v427;
const BV v428=x_i; (void)v428;
const BV v429=b_num("1"); (void)v429;
const BV v430=bi((int32_t)((uint32_t)v428.i+(uint32_t)v429.i)); (void)v430;
const BV v431=b_text_byte_at(v427, v430); (void)v431;
const BV v432=b_num("47"); (void)v432;
const BV v433=bb(b_cmp(v431,v432)==0); (void)v433;
v426=v433;}
const BV v434=v426; (void)v434;
const BV v435=bb(!v434.i); (void)v435;
v420=v435;}
const BV v436=v420; (void)v436;
if(!v436.i)break;
const BV v437=x_src; (void)v437;
const BV v438=x_i; (void)v438;
const BV v439=b_text_byte_at(v437, v438); (void)v439;
const BV v440=b_num("10"); (void)v440;
const BV v441=bb(b_cmp(v439,v440)==0); (void)v441;
if(v441.i){
const BV v442=x_line; (void)v442;
const BV v443=b_num("1"); (void)v443;
const BV v444=bi((int32_t)((uint32_t)v442.i+(uint32_t)v443.i)); (void)v444;
x_line=v444;
}
const BV v445=x_i; (void)v445;
const BV v446=b_num("1"); (void)v446;
const BV v447=bi((int32_t)((uint32_t)v445.i+(uint32_t)v446.i)); (void)v447;
x_i=v447;
}
const BV v448=x_i; (void)v448;
const BV v449=x_n; (void)v449;
const BV v450=bb(b_cmp(v448,v449)>=0); (void)v450;
if(v450.i){
const BV v451=b_num("1"); (void)v451;
const BV v452=bi((int32_t)(0u-(uint32_t)v451.i)); (void)v452;
const BV v453=x_src; (void)v453;
const BV v454=x_i; (void)v454;
const BV v455=x_i; (void)v455;
const BV v456=x_opened; (void)v456;
const BV v457=x_line; (void)v457;
const BV v458=f_tok(v452, v453, v454, v455, v456, v457); (void)v458;
return v458;
}
const BV v459=x_i; (void)v459;
const BV v460=b_num("2"); (void)v460;
const BV v461=bi((int32_t)((uint32_t)v459.i+(uint32_t)v460.i)); (void)v461;
x_i=v461;
}else{
break;
}
}
}
}
}
const BV v462=x_i; (void)v462;
const BV v463=x_n; (void)v463;
const BV v464=bb(b_cmp(v462,v463)>=0); (void)v464;
if(v464.i){
const BV v465=b_num("0"); (void)v465;
const BV v466=x_src; (void)v466;
const BV v467=x_n; (void)v467;
const BV v468=x_n; (void)v468;
const BV v469=x_line; (void)v469;
const BV v470=x_line; (void)v470;
const BV v471=f_tok(v465, v466, v467, v468, v469, v470); (void)v471;
return v471;
}
const BV v472=x_i; (void)v472;
BV x_start=v472; (void)x_start;
const BV v473=x_line; (void)v473;
BV x_start_line=v473; (void)x_start_line;
const BV v474=x_src; (void)v474;
const BV v475=x_i; (void)v475;
const BV v476=b_text_byte_at(v474, v475); (void)v476;
BV x_c=v476; (void)x_c;
const BV v477=x_c; (void)v477;
const BV v478=f_letter(v477); (void)v478;
if(v478.i){
const BV v479=x_i; (void)v479;
const BV v480=b_num("1"); (void)v480;
const BV v481=bi((int32_t)((uint32_t)v479.i+(uint32_t)v480.i)); (void)v481;
x_i=v481;
for(;;){
const BV v482=x_src; (void)v482;
const BV v483=x_i; (void)v483;
const BV v484=b_text_byte_at(v482, v483); (void)v484;
const BV v485=f_ident(v484); (void)v485;
if(!v485.i)break;
const BV v486=x_i; (void)v486;
const BV v487=b_num("1"); (void)v487;
const BV v488=bi((int32_t)((uint32_t)v486.i+(uint32_t)v487.i)); (void)v488;
x_i=v488;
}
const BV v489=x_src; (void)v489;
const BV v490=x_start; (void)v490;
const BV v491=x_i; (void)v491;
const BV v492=b_text_slice(v489, v490, v491); (void)v492;
const BV v493=f_keyword(v492); (void)v493;
if(v493.i){
const BV v494=b_num("5"); (void)v494;
const BV v495=x_src; (void)v495;
const BV v496=x_start; (void)v496;
const BV v497=x_i; (void)v497;
const BV v498=x_start_line; (void)v498;
const BV v499=x_line; (void)v499;
const BV v500=f_tok(v494, v495, v496, v497, v498, v499); (void)v500;
return v500;
}
const BV v501=b_num("1"); (void)v501;
const BV v502=x_src; (void)v502;
const BV v503=x_start; (void)v503;
const BV v504=x_i; (void)v504;
const BV v505=x_start_line; (void)v505;
const BV v506=x_line; (void)v506;
const BV v507=f_tok(v501, v502, v503, v504, v505, v506); (void)v507;
return v507;
}
const BV v508=x_c; (void)v508;
const BV v509=f_digit(v508); (void)v509;
if(v509.i){
const BV v510=x_i; (void)v510;
const BV v511=b_num("1"); (void)v511;
const BV v512=bi((int32_t)((uint32_t)v510.i+(uint32_t)v511.i)); (void)v512;
x_i=v512;
const BV v513=x_c; (void)v513;
const BV v514=b_num("48"); (void)v514;
const BV v515=bb(b_cmp(v513,v514)==0); (void)v515;
BV v516=v515;
if(v515.i){
const BV v517=x_src; (void)v517;
const BV v518=x_i; (void)v518;
const BV v519=b_text_byte_at(v517, v518); (void)v519;
const BV v520=b_num("120"); (void)v520;
const BV v521=bb(b_cmp(v519,v520)==0); (void)v521;
BV v522=v521;
if(!v521.i){
const BV v523=x_src; (void)v523;
const BV v524=x_i; (void)v524;
const BV v525=b_text_byte_at(v523, v524); (void)v525;
const BV v526=b_num("88"); (void)v526;
const BV v527=bb(b_cmp(v525,v526)==0); (void)v527;
v522=v527;}
const BV v528=v522; (void)v528;
v516=v528;}
const BV v529=v516; (void)v529;
if(v529.i){
const BV v530=x_i; (void)v530;
const BV v531=b_num("1"); (void)v531;
const BV v532=bi((int32_t)((uint32_t)v530.i+(uint32_t)v531.i)); (void)v532;
x_i=v532;
const BV v533=x_src; (void)v533;
const BV v534=x_i; (void)v534;
const BV v535=b_text_byte_at(v533, v534); (void)v535;
const BV v536=f_hex(v535); (void)v536;
const BV v537=bb(!v536.i); (void)v537;
if(v537.i){
const BV v538=b_num("1"); (void)v538;
const BV v539=bi((int32_t)(0u-(uint32_t)v538.i)); (void)v539;
const BV v540=x_src; (void)v540;
const BV v541=x_start; (void)v541;
const BV v542=x_i; (void)v542;
const BV v543=x_line; (void)v543;
const BV v544=x_line; (void)v544;
const BV v545=f_tok(v539, v540, v541, v542, v543, v544); (void)v545;
return v545;
}
for(;;){
const BV v546=x_src; (void)v546;
const BV v547=x_i; (void)v547;
const BV v548=b_text_byte_at(v546, v547); (void)v548;
const BV v549=f_hex(v548); (void)v549;
if(!v549.i)break;
const BV v550=x_i; (void)v550;
const BV v551=b_num("1"); (void)v551;
const BV v552=bi((int32_t)((uint32_t)v550.i+(uint32_t)v551.i)); (void)v552;
x_i=v552;
}
}else{
for(;;){
const BV v553=x_src; (void)v553;
const BV v554=x_i; (void)v554;
const BV v555=b_text_byte_at(v553, v554); (void)v555;
const BV v556=f_digit(v555); (void)v556;
if(!v556.i)break;
const BV v557=x_i; (void)v557;
const BV v558=b_num("1"); (void)v558;
const BV v559=bi((int32_t)((uint32_t)v557.i+(uint32_t)v558.i)); (void)v559;
x_i=v559;
}
const BV v560=x_src; (void)v560;
const BV v561=x_i; (void)v561;
const BV v562=b_text_byte_at(v560, v561); (void)v562;
const BV v563=b_num("46"); (void)v563;
const BV v564=bb(b_cmp(v562,v563)==0); (void)v564;
BV v565=v564;
if(v564.i){
const BV v566=x_src; (void)v566;
const BV v567=x_i; (void)v567;
const BV v568=b_num("1"); (void)v568;
const BV v569=bi((int32_t)((uint32_t)v567.i+(uint32_t)v568.i)); (void)v569;
const BV v570=b_text_byte_at(v566, v569); (void)v570;
const BV v571=f_digit(v570); (void)v571;
v565=v571;}
const BV v572=v565; (void)v572;
if(v572.i){
const BV v573=x_i; (void)v573;
const BV v574=b_num("1"); (void)v574;
const BV v575=bi((int32_t)((uint32_t)v573.i+(uint32_t)v574.i)); (void)v575;
x_i=v575;
for(;;){
const BV v576=x_src; (void)v576;
const BV v577=x_i; (void)v577;
const BV v578=b_text_byte_at(v576, v577); (void)v578;
const BV v579=f_digit(v578); (void)v579;
if(!v579.i)break;
const BV v580=x_i; (void)v580;
const BV v581=b_num("1"); (void)v581;
const BV v582=bi((int32_t)((uint32_t)v580.i+(uint32_t)v581.i)); (void)v582;
x_i=v582;
}
}
const BV v583=x_src; (void)v583;
const BV v584=x_i; (void)v584;
const BV v585=b_text_byte_at(v583, v584); (void)v585;
const BV v586=b_num("101"); (void)v586;
const BV v587=bb(b_cmp(v585,v586)==0); (void)v587;
BV v588=v587;
if(!v587.i){
const BV v589=x_src; (void)v589;
const BV v590=x_i; (void)v590;
const BV v591=b_text_byte_at(v589, v590); (void)v591;
const BV v592=b_num("69"); (void)v592;
const BV v593=bb(b_cmp(v591,v592)==0); (void)v593;
v588=v593;}
const BV v594=v588; (void)v594;
if(v594.i){
const BV v595=x_i; (void)v595;
const BV v596=b_num("1"); (void)v596;
const BV v597=bi((int32_t)((uint32_t)v595.i+(uint32_t)v596.i)); (void)v597;
x_i=v597;
const BV v598=x_src; (void)v598;
const BV v599=x_i; (void)v599;
const BV v600=b_text_byte_at(v598, v599); (void)v600;
const BV v601=b_num("43"); (void)v601;
const BV v602=bb(b_cmp(v600,v601)==0); (void)v602;
BV v603=v602;
if(!v602.i){
const BV v604=x_src; (void)v604;
const BV v605=x_i; (void)v605;
const BV v606=b_text_byte_at(v604, v605); (void)v606;
const BV v607=b_num("45"); (void)v607;
const BV v608=bb(b_cmp(v606,v607)==0); (void)v608;
v603=v608;}
const BV v609=v603; (void)v609;
if(v609.i){
const BV v610=x_i; (void)v610;
const BV v611=b_num("1"); (void)v611;
const BV v612=bi((int32_t)((uint32_t)v610.i+(uint32_t)v611.i)); (void)v612;
x_i=v612;
}
const BV v613=x_src; (void)v613;
const BV v614=x_i; (void)v614;
const BV v615=b_text_byte_at(v613, v614); (void)v615;
const BV v616=f_digit(v615); (void)v616;
const BV v617=bb(!v616.i); (void)v617;
if(v617.i){
const BV v618=b_num("1"); (void)v618;
const BV v619=bi((int32_t)(0u-(uint32_t)v618.i)); (void)v619;
const BV v620=x_src; (void)v620;
const BV v621=x_start; (void)v621;
const BV v622=x_i; (void)v622;
const BV v623=x_line; (void)v623;
const BV v624=x_line; (void)v624;
const BV v625=f_tok(v619, v620, v621, v622, v623, v624); (void)v625;
return v625;
}
for(;;){
const BV v626=x_src; (void)v626;
const BV v627=x_i; (void)v627;
const BV v628=b_text_byte_at(v626, v627); (void)v628;
const BV v629=f_digit(v628); (void)v629;
if(!v629.i)break;
const BV v630=x_i; (void)v630;
const BV v631=b_num("1"); (void)v631;
const BV v632=bi((int32_t)((uint32_t)v630.i+(uint32_t)v631.i)); (void)v632;
x_i=v632;
}
}
}
const BV v633=b_num("2"); (void)v633;
const BV v634=x_src; (void)v634;
const BV v635=x_start; (void)v635;
const BV v636=x_i; (void)v636;
const BV v637=x_start_line; (void)v637;
const BV v638=x_line; (void)v638;
const BV v639=f_tok(v633, v634, v635, v636, v637, v638); (void)v639;
return v639;
}
const BV v640=x_c; (void)v640;
const BV v641=b_num("39"); (void)v641;
const BV v642=bb(b_cmp(v640,v641)==0); (void)v642;
if(v642.i){
const BV v643=x_i; (void)v643;
const BV v644=b_num("1"); (void)v644;
const BV v645=bi((int32_t)((uint32_t)v643.i+(uint32_t)v644.i)); (void)v645;
x_i=v645;
const BV v646=x_i; (void)v646;
const BV v647=x_n; (void)v647;
const BV v648=bb(b_cmp(v646,v647)>=0); (void)v648;
BV v649=v648;
if(!v648.i){
const BV v650=x_src; (void)v650;
const BV v651=x_i; (void)v651;
const BV v652=b_text_byte_at(v650, v651); (void)v652;
const BV v653=b_num("10"); (void)v653;
const BV v654=bb(b_cmp(v652,v653)==0); (void)v654;
v649=v654;}
const BV v655=v649; (void)v655;
if(v655.i){
const BV v656=b_num("1"); (void)v656;
const BV v657=bi((int32_t)(0u-(uint32_t)v656.i)); (void)v657;
const BV v658=x_src; (void)v658;
const BV v659=x_start; (void)v659;
const BV v660=x_i; (void)v660;
const BV v661=x_start_line; (void)v661;
const BV v662=x_line; (void)v662;
const BV v663=f_tok(v657, v658, v659, v660, v661, v662); (void)v663;
return v663;
}
const BV v664=x_src; (void)v664;
const BV v665=x_i; (void)v665;
const BV v666=b_text_byte_at(v664, v665); (void)v666;
const BV v667=b_num("92"); (void)v667;
const BV v668=bb(b_cmp(v666,v667)==0); (void)v668;
if(v668.i){
const BV v669=x_i; (void)v669;
const BV v670=b_num("1"); (void)v670;
const BV v671=bi((int32_t)((uint32_t)v669.i+(uint32_t)v670.i)); (void)v671;
x_i=v671;
}
const BV v672=x_i; (void)v672;
const BV v673=b_num("1"); (void)v673;
const BV v674=bi((int32_t)((uint32_t)v672.i+(uint32_t)v673.i)); (void)v674;
x_i=v674;
for(;;){
const BV v675=x_src; (void)v675;
const BV v676=x_i; (void)v676;
const BV v677=b_text_byte_at(v675, v676); (void)v677;
const BV v678=b_num("128"); (void)v678;
const BV v679=bb(b_cmp(v677,v678)>=0); (void)v679;
BV v680=v679;
if(v679.i){
const BV v681=x_src; (void)v681;
const BV v682=x_i; (void)v682;
const BV v683=b_text_byte_at(v681, v682); (void)v683;
const BV v684=b_num("192"); (void)v684;
const BV v685=bb(b_cmp(v683,v684)<0); (void)v685;
v680=v685;}
const BV v686=v680; (void)v686;
if(!v686.i)break;
const BV v687=x_i; (void)v687;
const BV v688=b_num("1"); (void)v688;
const BV v689=bi((int32_t)((uint32_t)v687.i+(uint32_t)v688.i)); (void)v689;
x_i=v689;
}
const BV v690=x_src; (void)v690;
const BV v691=x_i; (void)v691;
const BV v692=b_text_byte_at(v690, v691); (void)v692;
const BV v693=b_num("39"); (void)v693;
const BV v694=bb(b_cmp(v692,v693)!=0); (void)v694;
if(v694.i){
const BV v695=b_num("1"); (void)v695;
const BV v696=bi((int32_t)(0u-(uint32_t)v695.i)); (void)v696;
const BV v697=x_src; (void)v697;
const BV v698=x_start; (void)v698;
const BV v699=x_i; (void)v699;
const BV v700=x_start_line; (void)v700;
const BV v701=x_line; (void)v701;
const BV v702=f_tok(v696, v697, v698, v699, v700, v701); (void)v702;
return v702;
}
const BV v703=b_num("3"); (void)v703;
const BV v704=x_src; (void)v704;
const BV v705=x_start; (void)v705;
const BV v706=x_i; (void)v706;
const BV v707=b_num("1"); (void)v707;
const BV v708=bi((int32_t)((uint32_t)v706.i+(uint32_t)v707.i)); (void)v708;
const BV v709=x_start_line; (void)v709;
const BV v710=x_line; (void)v710;
const BV v711=f_tok(v703, v704, v705, v708, v709, v710); (void)v711;
return v711;
}
const BV v712=x_c; (void)v712;
const BV v713=b_num("34"); (void)v713;
const BV v714=bb(b_cmp(v712,v713)==0); (void)v714;
if(v714.i){
const BV v715=x_i; (void)v715;
const BV v716=b_num("1"); (void)v716;
const BV v717=bi((int32_t)((uint32_t)v715.i+(uint32_t)v716.i)); (void)v717;
x_i=v717;
for(;;){
const BV v718=x_i; (void)v718;
const BV v719=x_n; (void)v719;
const BV v720=bb(b_cmp(v718,v719)<0); (void)v720;
BV v721=v720;
if(v720.i){
const BV v722=x_src; (void)v722;
const BV v723=x_i; (void)v723;
const BV v724=b_text_byte_at(v722, v723); (void)v724;
const BV v725=x_c; (void)v725;
const BV v726=bb(b_cmp(v724,v725)!=0); (void)v726;
v721=v726;}
const BV v727=v721; (void)v727;
if(!v727.i)break;
const BV v728=x_src; (void)v728;
const BV v729=x_i; (void)v729;
const BV v730=b_text_byte_at(v728, v729); (void)v730;
BV x_b=v730; (void)x_b;
const BV v731=x_b; (void)v731;
const BV v732=b_num("10"); (void)v732;
const BV v733=bb(b_cmp(v731,v732)==0); (void)v733;
if(v733.i){
const BV v734=b_num("1"); (void)v734;
const BV v735=bi((int32_t)(0u-(uint32_t)v734.i)); (void)v735;
const BV v736=x_src; (void)v736;
const BV v737=x_start; (void)v737;
const BV v738=x_i; (void)v738;
const BV v739=x_start_line; (void)v739;
const BV v740=x_line; (void)v740;
const BV v741=f_tok(v735, v736, v737, v738, v739, v740); (void)v741;
return v741;
}
const BV v742=x_b; (void)v742;
const BV v743=b_num("92"); (void)v743;
const BV v744=bb(b_cmp(v742,v743)==0); (void)v744;
if(v744.i){
const BV v745=x_i; (void)v745;
const BV v746=b_num("1"); (void)v746;
const BV v747=bi((int32_t)((uint32_t)v745.i+(uint32_t)v746.i)); (void)v747;
x_i=v747;
const BV v748=x_i; (void)v748;
const BV v749=x_n; (void)v749;
const BV v750=bb(b_cmp(v748,v749)>=0); (void)v750;
BV v751=v750;
if(!v750.i){
const BV v752=x_src; (void)v752;
const BV v753=x_i; (void)v753;
const BV v754=b_text_byte_at(v752, v753); (void)v754;
const BV v755=b_num("10"); (void)v755;
const BV v756=bb(b_cmp(v754,v755)==0); (void)v756;
v751=v756;}
const BV v757=v751; (void)v757;
if(v757.i){
const BV v758=b_num("1"); (void)v758;
const BV v759=bi((int32_t)(0u-(uint32_t)v758.i)); (void)v759;
const BV v760=x_src; (void)v760;
const BV v761=x_start; (void)v761;
const BV v762=x_i; (void)v762;
const BV v763=x_start_line; (void)v763;
const BV v764=x_line; (void)v764;
const BV v765=f_tok(v759, v760, v761, v762, v763, v764); (void)v765;
return v765;
}
}
const BV v766=x_i; (void)v766;
const BV v767=b_num("1"); (void)v767;
const BV v768=bi((int32_t)((uint32_t)v766.i+(uint32_t)v767.i)); (void)v768;
x_i=v768;
}
const BV v769=x_i; (void)v769;
const BV v770=x_n; (void)v770;
const BV v771=bb(b_cmp(v769,v770)>=0); (void)v771;
if(v771.i){
const BV v772=b_num("1"); (void)v772;
const BV v773=bi((int32_t)(0u-(uint32_t)v772.i)); (void)v773;
const BV v774=x_src; (void)v774;
const BV v775=x_start; (void)v775;
const BV v776=x_i; (void)v776;
const BV v777=x_start_line; (void)v777;
const BV v778=x_line; (void)v778;
const BV v779=f_tok(v773, v774, v775, v776, v777, v778); (void)v779;
return v779;
}
const BV v780=b_num("3"); (void)v780;
const BV v781=x_src; (void)v781;
const BV v782=x_start; (void)v782;
const BV v783=x_i; (void)v783;
const BV v784=b_num("1"); (void)v784;
const BV v785=bi((int32_t)((uint32_t)v783.i+(uint32_t)v784.i)); (void)v785;
const BV v786=x_start_line; (void)v786;
const BV v787=x_line; (void)v787;
const BV v788=f_tok(v780, v781, v782, v785, v786, v787); (void)v788;
return v788;
}
const BV v789=x_src; (void)v789;
const BV v790=x_i; (void)v790;
const BV v791=x_i; (void)v791;
const BV v792=b_num("2"); (void)v792;
const BV v793=bi((int32_t)((uint32_t)v791.i+(uint32_t)v792.i)); (void)v793;
const BV v794=b_text_slice(v789, v790, v793); (void)v794;
BV x_pair=v794; (void)x_pair;
const BV v795=x_pair; (void)v795;
const BV v796=bt("->"); (void)v796;
const BV v797=bb(b_cmp(v795,v796)==0); (void)v797;
BV v798=v797;
if(!v797.i){
const BV v799=x_pair; (void)v799;
const BV v800=bt("=>"); (void)v800;
const BV v801=bb(b_cmp(v799,v800)==0); (void)v801;
v798=v801;}
const BV v802=v798; (void)v802;
BV v803=v802;
if(!v802.i){
const BV v804=x_pair; (void)v804;
const BV v805=bt("=="); (void)v805;
const BV v806=bb(b_cmp(v804,v805)==0); (void)v806;
v803=v806;}
const BV v807=v803; (void)v807;
BV v808=v807;
if(!v807.i){
const BV v809=x_pair; (void)v809;
const BV v810=bt("!="); (void)v810;
const BV v811=bb(b_cmp(v809,v810)==0); (void)v811;
v808=v811;}
const BV v812=v808; (void)v812;
BV v813=v812;
if(!v812.i){
const BV v814=x_pair; (void)v814;
const BV v815=bt("<="); (void)v815;
const BV v816=bb(b_cmp(v814,v815)==0); (void)v816;
v813=v816;}
const BV v817=v813; (void)v817;
BV v818=v817;
if(!v817.i){
const BV v819=x_pair; (void)v819;
const BV v820=bt(">="); (void)v820;
const BV v821=bb(b_cmp(v819,v820)==0); (void)v821;
v818=v821;}
const BV v822=v818; (void)v822;
BV v823=v822;
if(!v822.i){
const BV v824=x_pair; (void)v824;
const BV v825=bt("&&"); (void)v825;
const BV v826=bb(b_cmp(v824,v825)==0); (void)v826;
v823=v826;}
const BV v827=v823; (void)v827;
BV v828=v827;
if(!v827.i){
const BV v829=x_pair; (void)v829;
const BV v830=bt("||"); (void)v830;
const BV v831=bb(b_cmp(v829,v830)==0); (void)v831;
v828=v831;}
const BV v832=v828; (void)v832;
BV v833=v832;
if(!v832.i){
const BV v834=x_pair; (void)v834;
const BV v835=bt(".."); (void)v835;
const BV v836=bb(b_cmp(v834,v835)==0); (void)v836;
v833=v836;}
const BV v837=v833; (void)v837;
BV v838=v837;
if(!v837.i){
const BV v839=x_pair; (void)v839;
const BV v840=bt("<<"); (void)v840;
const BV v841=bb(b_cmp(v839,v840)==0); (void)v841;
v838=v841;}
const BV v842=v838; (void)v842;
BV v843=v842;
if(!v842.i){
const BV v844=x_pair; (void)v844;
const BV v845=bt(">>"); (void)v845;
const BV v846=bb(b_cmp(v844,v845)==0); (void)v846;
v843=v846;}
const BV v847=v843; (void)v847;
BV v848=v847;
if(!v847.i){
const BV v849=x_pair; (void)v849;
const BV v850=bt("+="); (void)v850;
const BV v851=bb(b_cmp(v849,v850)==0); (void)v851;
v848=v851;}
const BV v852=v848; (void)v852;
BV v853=v852;
if(!v852.i){
const BV v854=x_pair; (void)v854;
const BV v855=bt("-="); (void)v855;
const BV v856=bb(b_cmp(v854,v855)==0); (void)v856;
v853=v856;}
const BV v857=v853; (void)v857;
BV v858=v857;
if(!v857.i){
const BV v859=x_pair; (void)v859;
const BV v860=bt("*="); (void)v860;
const BV v861=bb(b_cmp(v859,v860)==0); (void)v861;
v858=v861;}
const BV v862=v858; (void)v862;
BV v863=v862;
if(!v862.i){
const BV v864=x_pair; (void)v864;
const BV v865=bt("/="); (void)v865;
const BV v866=bb(b_cmp(v864,v865)==0); (void)v866;
v863=v866;}
const BV v867=v863; (void)v867;
BV v868=v867;
if(!v867.i){
const BV v869=x_pair; (void)v869;
const BV v870=bt("%="); (void)v870;
const BV v871=bb(b_cmp(v869,v870)==0); (void)v871;
v868=v871;}
const BV v872=v868; (void)v872;
if(v872.i){
const BV v873=b_num("4"); (void)v873;
const BV v874=x_src; (void)v874;
const BV v875=x_start; (void)v875;
const BV v876=x_i; (void)v876;
const BV v877=b_num("2"); (void)v877;
const BV v878=bi((int32_t)((uint32_t)v876.i+(uint32_t)v877.i)); (void)v878;
const BV v879=x_start_line; (void)v879;
const BV v880=x_line; (void)v880;
const BV v881=f_tok(v873, v874, v875, v878, v879, v880); (void)v881;
return v881;
}
const BV v882=x_c; (void)v882;
const BV v883=b_num("43"); (void)v883;
const BV v884=bb(b_cmp(v882,v883)==0); (void)v884;
BV v885=v884;
if(!v884.i){
const BV v886=x_c; (void)v886;
const BV v887=b_num("45"); (void)v887;
const BV v888=bb(b_cmp(v886,v887)==0); (void)v888;
v885=v888;}
const BV v889=v885; (void)v889;
BV v890=v889;
if(!v889.i){
const BV v891=x_c; (void)v891;
const BV v892=b_num("42"); (void)v892;
const BV v893=bb(b_cmp(v891,v892)==0); (void)v893;
v890=v893;}
const BV v894=v890; (void)v894;
BV v895=v894;
if(!v894.i){
const BV v896=x_c; (void)v896;
const BV v897=b_num("47"); (void)v897;
const BV v898=bb(b_cmp(v896,v897)==0); (void)v898;
v895=v898;}
const BV v899=v895; (void)v899;
BV v900=v899;
if(!v899.i){
const BV v901=x_c; (void)v901;
const BV v902=b_num("37"); (void)v902;
const BV v903=bb(b_cmp(v901,v902)==0); (void)v903;
v900=v903;}
const BV v904=v900; (void)v904;
BV v905=v904;
if(!v904.i){
const BV v906=x_c; (void)v906;
const BV v907=b_num("61"); (void)v907;
const BV v908=bb(b_cmp(v906,v907)==0); (void)v908;
v905=v908;}
const BV v909=v905; (void)v909;
BV v910=v909;
if(!v909.i){
const BV v911=x_c; (void)v911;
const BV v912=b_num("60"); (void)v912;
const BV v913=bb(b_cmp(v911,v912)==0); (void)v913;
v910=v913;}
const BV v914=v910; (void)v914;
BV v915=v914;
if(!v914.i){
const BV v916=x_c; (void)v916;
const BV v917=b_num("62"); (void)v917;
const BV v918=bb(b_cmp(v916,v917)==0); (void)v918;
v915=v918;}
const BV v919=v915; (void)v919;
BV v920=v919;
if(!v919.i){
const BV v921=x_c; (void)v921;
const BV v922=b_num("33"); (void)v922;
const BV v923=bb(b_cmp(v921,v922)==0); (void)v923;
v920=v923;}
const BV v924=v920; (void)v924;
BV v925=v924;
if(!v924.i){
const BV v926=x_c; (void)v926;
const BV v927=b_num("63"); (void)v927;
const BV v928=bb(b_cmp(v926,v927)==0); (void)v928;
v925=v928;}
const BV v929=v925; (void)v929;
BV v930=v929;
if(!v929.i){
const BV v931=x_c; (void)v931;
const BV v932=b_num("38"); (void)v932;
const BV v933=bb(b_cmp(v931,v932)==0); (void)v933;
v930=v933;}
const BV v934=v930; (void)v934;
BV v935=v934;
if(!v934.i){
const BV v936=x_c; (void)v936;
const BV v937=b_num("124"); (void)v937;
const BV v938=bb(b_cmp(v936,v937)==0); (void)v938;
v935=v938;}
const BV v939=v935; (void)v939;
BV v940=v939;
if(!v939.i){
const BV v941=x_c; (void)v941;
const BV v942=b_num("94"); (void)v942;
const BV v943=bb(b_cmp(v941,v942)==0); (void)v943;
v940=v943;}
const BV v944=v940; (void)v944;
BV v945=v944;
if(!v944.i){
const BV v946=x_c; (void)v946;
const BV v947=b_num("40"); (void)v947;
const BV v948=bb(b_cmp(v946,v947)==0); (void)v948;
v945=v948;}
const BV v949=v945; (void)v949;
BV v950=v949;
if(!v949.i){
const BV v951=x_c; (void)v951;
const BV v952=b_num("41"); (void)v952;
const BV v953=bb(b_cmp(v951,v952)==0); (void)v953;
v950=v953;}
const BV v954=v950; (void)v954;
BV v955=v954;
if(!v954.i){
const BV v956=x_c; (void)v956;
const BV v957=b_num("123"); (void)v957;
const BV v958=bb(b_cmp(v956,v957)==0); (void)v958;
v955=v958;}
const BV v959=v955; (void)v959;
BV v960=v959;
if(!v959.i){
const BV v961=x_c; (void)v961;
const BV v962=b_num("125"); (void)v962;
const BV v963=bb(b_cmp(v961,v962)==0); (void)v963;
v960=v963;}
const BV v964=v960; (void)v964;
BV v965=v964;
if(!v964.i){
const BV v966=x_c; (void)v966;
const BV v967=b_num("91"); (void)v967;
const BV v968=bb(b_cmp(v966,v967)==0); (void)v968;
v965=v968;}
const BV v969=v965; (void)v969;
BV v970=v969;
if(!v969.i){
const BV v971=x_c; (void)v971;
const BV v972=b_num("93"); (void)v972;
const BV v973=bb(b_cmp(v971,v972)==0); (void)v973;
v970=v973;}
const BV v974=v970; (void)v974;
BV v975=v974;
if(!v974.i){
const BV v976=x_c; (void)v976;
const BV v977=b_num("44"); (void)v977;
const BV v978=bb(b_cmp(v976,v977)==0); (void)v978;
v975=v978;}
const BV v979=v975; (void)v979;
BV v980=v979;
if(!v979.i){
const BV v981=x_c; (void)v981;
const BV v982=b_num("58"); (void)v982;
const BV v983=bb(b_cmp(v981,v982)==0); (void)v983;
v980=v983;}
const BV v984=v980; (void)v984;
BV v985=v984;
if(!v984.i){
const BV v986=x_c; (void)v986;
const BV v987=b_num("59"); (void)v987;
const BV v988=bb(b_cmp(v986,v987)==0); (void)v988;
v985=v988;}
const BV v989=v985; (void)v989;
BV v990=v989;
if(!v989.i){
const BV v991=x_c; (void)v991;
const BV v992=b_num("46"); (void)v992;
const BV v993=bb(b_cmp(v991,v992)==0); (void)v993;
v990=v993;}
const BV v994=v990; (void)v994;
if(v994.i){
const BV v995=b_num("4"); (void)v995;
const BV v996=x_src; (void)v996;
const BV v997=x_start; (void)v997;
const BV v998=x_i; (void)v998;
const BV v999=b_num("1"); (void)v999;
const BV v1000=bi((int32_t)((uint32_t)v998.i+(uint32_t)v999.i)); (void)v1000;
const BV v1001=x_start_line; (void)v1001;
const BV v1002=x_line; (void)v1002;
const BV v1003=f_tok(v995, v996, v997, v1000, v1001, v1002); (void)v1003;
return v1003;
}
const BV v1004=b_num("1"); (void)v1004;
const BV v1005=bi((int32_t)(0u-(uint32_t)v1004.i)); (void)v1005;
const BV v1006=x_src; (void)v1006;
const BV v1007=x_start; (void)v1007;
const BV v1008=x_i; (void)v1008;
const BV v1009=x_start_line; (void)v1009;
const BV v1010=x_line; (void)v1010;
const BV v1011=f_tok(v1005, v1006, v1007, v1008, v1009, v1010); (void)v1011;
return v1011;
return bi(0);}
BV f_advance(BV x_input){
(void)x_input;
const BV v1012=x_input; (void)v1012;
const BV v1013=b_field(v1012,7); (void)v1013;
const BV v1014=b_num("0"); (void)v1014;
const BV v1015=bb(b_cmp(v1013,v1014)!=0); (void)v1015;
if(v1015.i){
const BV v1016=x_input; (void)v1016;
return v1016;
}
const BV v1017=x_input; (void)v1017;
BV x_s=v1017; (void)x_s;
const BV v1018=x_s; (void)v1018;
const BV v1019=b_field(v1018,0); (void)v1019;
const BV v1020=x_s; (void)v1020;
const BV v1021=b_field(v1020,1); (void)v1021;
const BV v1022=x_s; (void)v1022;
const BV v1023=b_field(v1022,2); (void)v1023;
const BV v1024=f_scan(v1019, v1021, v1023); (void)v1024;
BV x_t=v1024; (void)x_t;
const BV v1025=x_t; (void)v1025;
const BV v1026=b_field(v1025,2); (void)v1026;
x_s=b_with(x_s,1,v1026);
const BV v1027=x_t; (void)v1027;
const BV v1028=b_field(v1027,4); (void)v1028;
x_s=b_with(x_s,2,v1028);
const BV v1029=x_t; (void)v1029;
const BV v1030=b_field(v1029,3); (void)v1030;
x_s=b_with(x_s,5,v1030);
const BV v1031=x_t; (void)v1031;
const BV v1032=b_field(v1031,1); (void)v1032;
x_s=b_with(x_s,4,v1032);
const BV v1033=x_t; (void)v1033;
const BV v1034=b_field(v1033,0); (void)v1034;
x_s=b_with(x_s,3,v1034);
const BV v1035=x_t; (void)v1035;
const BV v1036=b_field(v1035,0); (void)v1036;
const BV v1037=b_num("0"); (void)v1037;
const BV v1038=bb(b_cmp(v1036,v1037)>0); (void)v1038;
BV v1039=v1038;
if(v1038.i){
const BV v1040=x_t; (void)v1040;
const BV v1041=b_field(v1040,0); (void)v1041;
const BV v1042=b_num("6"); (void)v1042;
const BV v1043=bb(b_cmp(v1041,v1042)!=0); (void)v1043;
v1039=v1043;}
const BV v1044=v1039; (void)v1044;
if(v1044.i){
const BV v1045=x_s; (void)v1045;
const BV v1046=b_field(v1045,6); (void)v1046;
const BV v1047=b_num("1"); (void)v1047;
const BV v1048=bi((int32_t)((uint32_t)v1046.i+(uint32_t)v1047.i)); (void)v1048;
x_s=b_with(x_s,6,v1048);
}
const BV v1049=x_t; (void)v1049;
const BV v1050=b_field(v1049,0); (void)v1050;
const BV v1051=b_num("0"); (void)v1051;
const BV v1052=bb(b_cmp(v1050,v1051)<0); (void)v1052;
if(v1052.i){
const BV v1053=x_t; (void)v1053;
const BV v1054=b_field(v1053,3); (void)v1054;
x_s=b_with(x_s,7,v1054);
}
const BV v1055=x_s; (void)v1055;
return v1055;
return bi(0);}
BV f_fail(BV x_input){
(void)x_input;
const BV v1056=x_input; (void)v1056;
BV x_s=v1056; (void)x_s;
const BV v1057=x_s; (void)v1057;
const BV v1058=b_field(v1057,7); (void)v1058;
const BV v1059=b_num("0"); (void)v1059;
const BV v1060=bb(b_cmp(v1058,v1059)==0); (void)v1060;
if(v1060.i){
const BV v1061=x_s; (void)v1061;
const BV v1062=b_field(v1061,5); (void)v1062;
x_s=b_with(x_s,7,v1062);
}
const BV v1063=b_num("1"); (void)v1063;
const BV v1064=bi((int32_t)(0u-(uint32_t)v1063.i)); (void)v1064;
x_s=b_with(x_s,3,v1064);
const BV v1065=bt(""); (void)v1065;
x_s=b_with(x_s,4,v1065);
const BV v1066=x_s; (void)v1066;
return v1066;
return bi(0);}
BV f_need(BV x_input, BV x_token){
(void)x_input;
(void)x_token;
const BV v1067=x_input; (void)v1067;
const BV v1068=b_field(v1067,4); (void)v1068;
const BV v1069=x_token; (void)v1069;
const BV v1070=bb(b_cmp(v1068,v1069)!=0); (void)v1070;
if(v1070.i){
const BV v1071=x_input; (void)v1071;
const BV v1072=f_fail(v1071); (void)v1072;
return v1072;
}
const BV v1073=x_input; (void)v1073;
const BV v1074=f_advance(v1073); (void)v1074;
return v1074;
return bi(0);}
BV f_nameToken(BV x_input){
(void)x_input;
const BV v1075=x_input; (void)v1075;
const BV v1076=b_field(v1075,3); (void)v1076;
const BV v1077=b_num("1"); (void)v1077;
const BV v1078=bb(b_cmp(v1076,v1077)!=0); (void)v1078;
if(v1078.i){
const BV v1079=x_input; (void)v1079;
const BV v1080=f_fail(v1079); (void)v1080;
return v1080;
}
const BV v1081=x_input; (void)v1081;
const BV v1082=f_advance(v1081); (void)v1082;
return v1082;
return bi(0);}
BV f_skipEnds(BV x_input){
(void)x_input;
const BV v1083=x_input; (void)v1083;
BV x_s=v1083; (void)x_s;
for(;;){
const BV v1084=x_s; (void)v1084;
const BV v1085=b_field(v1084,3); (void)v1085;
const BV v1086=b_num("6"); (void)v1086;
const BV v1087=bb(b_cmp(v1085,v1086)==0); (void)v1087;
BV v1088=v1087;
if(!v1087.i){
const BV v1089=x_s; (void)v1089;
const BV v1090=b_field(v1089,4); (void)v1090;
const BV v1091=bt(";"); (void)v1091;
const BV v1092=bb(b_cmp(v1090,v1091)==0); (void)v1092;
v1088=v1092;}
const BV v1093=v1088; (void)v1093;
if(!v1093.i)break;
const BV v1094=x_s; (void)v1094;
const BV v1095=f_advance(v1094); (void)v1095;
x_s=v1095;
}
const BV v1096=x_s; (void)v1096;
return v1096;
return bi(0);}
BV f_makeNode(BV x_input, BV x_label, BV x_body){
(void)x_input;
(void)x_label;
(void)x_body;
const BV v1097=x_input; (void)v1097;
BV x_s=v1097; (void)x_s;
const BV v1098=x_label; (void)v1098;
x_s=b_with(x_s,13,v1098);
const BV v1099=x_body; (void)v1099;
x_s=b_with(x_s,14,v1099);
const BV v1100=bt("("); (void)v1100;
const BV v1101=x_label; (void)v1101;
const BV v1102=b_concat(v1100,v1101); (void)v1102;
const BV v1103=bt(" "); (void)v1103;
const BV v1104=b_concat(v1102,v1103); (void)v1104;
const BV v1105=x_body; (void)v1105;
const BV v1106=b_concat(v1104,v1105); (void)v1106;
const BV v1107=bt(")"); (void)v1107;
const BV v1108=b_concat(v1106,v1107); (void)v1108;
x_s=b_with(x_s,12,v1108);
const BV v1109=x_s; (void)v1109;
return v1109;
return bi(0);}
BV f_listNode(BV x_input, BV x_body){
(void)x_input;
(void)x_body;
const BV v1110=x_input; (void)v1110;
BV x_s=v1110; (void)x_s;
const BV v1111=bt("("); (void)v1111;
const BV v1112=x_body; (void)v1112;
const BV v1113=b_concat(v1111,v1112); (void)v1113;
const BV v1114=bt(")"); (void)v1114;
const BV v1115=b_concat(v1113,v1114); (void)v1115;
x_s=b_with(x_s,12,v1115);
const BV v1116=x_s; (void)v1116;
return v1116;
return bi(0);}
BV f_truth(BV x_flag){
(void)x_flag;
const BV v1117=x_flag; (void)v1117;
if(v1117.i){
const BV v1118=bt("true"); (void)v1118;
return v1118;
}
const BV v1119=bt("false"); (void)v1119;
return v1119;
return bi(0);}
BV f_typeNode(BV x_input){
(void)x_input;
const BV v1120=x_input; (void)v1120;
BV x_s=v1120; (void)x_s;
const BV v1121=x_s; (void)v1121;
const BV v1122=b_field(v1121,4); (void)v1122;
const BV v1123=bt("&"); (void)v1123;
const BV v1124=bb(b_cmp(v1122,v1123)==0); (void)v1124;
if(v1124.i){
const BV v1125=x_s; (void)v1125;
const BV v1126=f_advance(v1125); (void)v1126;
x_s=v1126;
const BV v1127=bt("Ref"); (void)v1127;
BV x_refName=v1127; (void)x_refName;
const BV v1128=x_s; (void)v1128;
const BV v1129=b_field(v1128,4); (void)v1129;
const BV v1130=bt("mut"); (void)v1130;
const BV v1131=bb(b_cmp(v1129,v1130)==0); (void)v1131;
if(v1131.i){
const BV v1132=x_s; (void)v1132;
const BV v1133=f_advance(v1132); (void)v1133;
x_s=v1133;
const BV v1134=bt("MutRef"); (void)v1134;
x_refName=v1134;
}
const BV v1135=x_s; (void)v1135;
const BV v1136=f_typeNode(v1135); (void)v1136;
x_s=v1136;
const BV v1137=x_s; (void)v1137;
const BV v1138=bt("TypeName"); (void)v1138;
const BV v1139=x_refName; (void)v1139;
const BV v1140=bt(" ("); (void)v1140;
const BV v1141=b_concat(v1139,v1140); (void)v1141;
const BV v1142=x_s; (void)v1142;
const BV v1143=b_field(v1142,12); (void)v1143;
const BV v1144=b_concat(v1141,v1143); (void)v1144;
const BV v1145=bt(")"); (void)v1145;
const BV v1146=b_concat(v1144,v1145); (void)v1146;
const BV v1147=f_makeNode(v1137, v1138, v1146); (void)v1147;
return v1147;
}
const BV v1148=x_s; (void)v1148;
const BV v1149=b_field(v1148,4); (void)v1149;
BV x_title=v1149; (void)x_title;
const BV v1150=x_s; (void)v1150;
const BV v1151=f_nameToken(v1150); (void)v1151;
x_s=v1151;
const BV v1152=bt(""); (void)v1152;
BV x_members=v1152; (void)x_members;
const BV v1153=x_s; (void)v1153;
const BV v1154=b_field(v1153,4); (void)v1154;
const BV v1155=bt("<"); (void)v1155;
const BV v1156=bb(b_cmp(v1154,v1155)==0); (void)v1156;
if(v1156.i){
const BV v1157=x_s; (void)v1157;
const BV v1158=f_advance(v1157); (void)v1158;
x_s=v1158;
for(;;){
const BV v1159=x_s; (void)v1159;
const BV v1160=b_field(v1159,7); (void)v1160;
const BV v1161=b_num("0"); (void)v1161;
const BV v1162=bb(b_cmp(v1160,v1161)==0); (void)v1162;
if(!v1162.i)break;
const BV v1163=x_s; (void)v1163;
const BV v1164=f_typeNode(v1163); (void)v1164;
x_s=v1164;
const BV v1165=x_members; (void)v1165;
const BV v1166=bt(" "); (void)v1166;
const BV v1167=b_concat(v1165,v1166); (void)v1167;
const BV v1168=x_s; (void)v1168;
const BV v1169=b_field(v1168,12); (void)v1169;
const BV v1170=b_concat(v1167,v1169); (void)v1170;
x_members=v1170;
const BV v1171=x_s; (void)v1171;
const BV v1172=b_field(v1171,4); (void)v1172;
const BV v1173=bt(","); (void)v1173;
const BV v1174=bb(b_cmp(v1172,v1173)!=0); (void)v1174;
if(v1174.i){
break;
}
const BV v1175=x_s; (void)v1175;
const BV v1176=f_advance(v1175); (void)v1176;
x_s=v1176;
}
const BV v1177=x_s; (void)v1177;
const BV v1178=b_field(v1177,4); (void)v1178;
const BV v1179=bt(">>"); (void)v1179;
const BV v1180=bb(b_cmp(v1178,v1179)==0); (void)v1180;
if(v1180.i){
const BV v1181=bt(">"); (void)v1181;
x_s=b_with(x_s,4,v1181);
}else{
const BV v1182=x_s; (void)v1182;
const BV v1183=bt(">"); (void)v1183;
const BV v1184=f_need(v1182, v1183); (void)v1184;
x_s=v1184;
}
}
const BV v1185=x_s; (void)v1185;
const BV v1186=bt("TypeName"); (void)v1186;
const BV v1187=x_title; (void)v1187;
const BV v1188=bt(" ("); (void)v1188;
const BV v1189=b_concat(v1187,v1188); (void)v1189;
const BV v1190=x_members; (void)v1190;
const BV v1191=b_concat(v1189,v1190); (void)v1191;
const BV v1192=bt(")"); (void)v1192;
const BV v1193=b_concat(v1191,v1192); (void)v1193;
const BV v1194=f_makeNode(v1185, v1186, v1193); (void)v1194;
return v1194;
return bi(0);}
BV f_names(BV x_input, BV x_closer, BV x_emptyOK){
(void)x_input;
(void)x_closer;
(void)x_emptyOK;
const BV v1195=x_input; (void)v1195;
const BV v1196=f_advance(v1195); (void)v1196;
BV x_s=v1196; (void)x_s;
const BV v1197=bt(""); (void)v1197;
BV x_body=v1197; (void)x_body;
const BV v1198=x_emptyOK; (void)v1198;
const BV v1199=bb(!v1198.i); (void)v1199;
BV v1200=v1199;
if(!v1199.i){
const BV v1201=x_s; (void)v1201;
const BV v1202=b_field(v1201,4); (void)v1202;
const BV v1203=x_closer; (void)v1203;
const BV v1204=bb(b_cmp(v1202,v1203)!=0); (void)v1204;
v1200=v1204;}
const BV v1205=v1200; (void)v1205;
if(v1205.i){
for(;;){
const BV v1206=x_s; (void)v1206;
const BV v1207=b_field(v1206,7); (void)v1207;
const BV v1208=b_num("0"); (void)v1208;
const BV v1209=bb(b_cmp(v1207,v1208)==0); (void)v1209;
if(!v1209.i)break;
const BV v1210=x_body; (void)v1210;
const BV v1211=bt(" "); (void)v1211;
const BV v1212=b_concat(v1210,v1211); (void)v1212;
const BV v1213=x_s; (void)v1213;
const BV v1214=b_field(v1213,4); (void)v1214;
const BV v1215=b_concat(v1212,v1214); (void)v1215;
x_body=v1215;
const BV v1216=x_s; (void)v1216;
const BV v1217=f_nameToken(v1216); (void)v1217;
x_s=v1217;
const BV v1218=x_s; (void)v1218;
const BV v1219=b_field(v1218,4); (void)v1219;
const BV v1220=bt(","); (void)v1220;
const BV v1221=bb(b_cmp(v1219,v1220)!=0); (void)v1221;
if(v1221.i){
break;
}
const BV v1222=x_s; (void)v1222;
const BV v1223=f_advance(v1222); (void)v1223;
x_s=v1223;
}
}
const BV v1224=x_s; (void)v1224;
const BV v1225=x_closer; (void)v1225;
const BV v1226=f_need(v1224, v1225); (void)v1226;
const BV v1227=x_body; (void)v1227;
const BV v1228=f_listNode(v1226, v1227); (void)v1228;
return v1228;
return bi(0);}
BV f_params(BV x_input, BV x_optional){
(void)x_input;
(void)x_optional;
const BV v1229=x_input; (void)v1229;
const BV v1230=bt("("); (void)v1230;
const BV v1231=f_need(v1229, v1230); (void)v1231;
BV x_s=v1231; (void)x_s;
const BV v1232=bt(""); (void)v1232;
BV x_body=v1232; (void)x_body;
const BV v1233=x_s; (void)v1233;
const BV v1234=b_field(v1233,4); (void)v1234;
const BV v1235=bt(")"); (void)v1235;
const BV v1236=bb(b_cmp(v1234,v1235)!=0); (void)v1236;
if(v1236.i){
for(;;){
const BV v1237=x_s; (void)v1237;
const BV v1238=b_field(v1237,7); (void)v1238;
const BV v1239=b_num("0"); (void)v1239;
const BV v1240=bb(b_cmp(v1238,v1239)==0); (void)v1240;
if(!v1240.i)break;
const BV v1241=x_s; (void)v1241;
const BV v1242=b_field(v1241,4); (void)v1242;
BV x_title=v1242; (void)x_title;
const BV v1243=x_s; (void)v1243;
const BV v1244=f_nameToken(v1243); (void)v1244;
x_s=v1244;
const BV v1245=bt("~"); (void)v1245;
BV x_ty=v1245; (void)x_ty;
const BV v1246=x_optional; (void)v1246;
const BV v1247=bb(!v1246.i); (void)v1247;
BV v1248=v1247;
if(!v1247.i){
const BV v1249=x_s; (void)v1249;
const BV v1250=b_field(v1249,4); (void)v1250;
const BV v1251=bt(":"); (void)v1251;
const BV v1252=bb(b_cmp(v1250,v1251)==0); (void)v1252;
v1248=v1252;}
const BV v1253=v1248; (void)v1253;
if(v1253.i){
const BV v1254=x_s; (void)v1254;
const BV v1255=bt(":"); (void)v1255;
const BV v1256=f_need(v1254, v1255); (void)v1256;
const BV v1257=f_typeNode(v1256); (void)v1257;
x_s=v1257;
const BV v1258=x_s; (void)v1258;
const BV v1259=b_field(v1258,12); (void)v1259;
x_ty=v1259;
}
const BV v1260=x_body; (void)v1260;
const BV v1261=bt(" (Parameter "); (void)v1261;
const BV v1262=b_concat(v1260,v1261); (void)v1262;
const BV v1263=x_title; (void)v1263;
const BV v1264=b_concat(v1262,v1263); (void)v1264;
const BV v1265=bt(" "); (void)v1265;
const BV v1266=b_concat(v1264,v1265); (void)v1266;
const BV v1267=x_ty; (void)v1267;
const BV v1268=b_concat(v1266,v1267); (void)v1268;
const BV v1269=bt(")"); (void)v1269;
const BV v1270=b_concat(v1268,v1269); (void)v1270;
x_body=v1270;
const BV v1271=x_s; (void)v1271;
const BV v1272=b_field(v1271,4); (void)v1272;
const BV v1273=bt(","); (void)v1273;
const BV v1274=bb(b_cmp(v1272,v1273)!=0); (void)v1274;
if(v1274.i){
break;
}
const BV v1275=x_s; (void)v1275;
const BV v1276=f_advance(v1275); (void)v1276;
x_s=v1276;
}
}
const BV v1277=x_s; (void)v1277;
const BV v1278=bt(")"); (void)v1278;
const BV v1279=f_need(v1277, v1278); (void)v1279;
const BV v1280=x_body; (void)v1280;
const BV v1281=f_listNode(v1279, v1280); (void)v1281;
return v1281;
return bi(0);}
BV f_power(BV x_op){
(void)x_op;
const BV v1282=x_op; (void)v1282;
const BV v1283=bt("||"); (void)v1283;
const BV v1284=bb(b_cmp(v1282,v1283)==0); (void)v1284;
if(v1284.i){
const BV v1285=b_num("1"); (void)v1285;
return v1285;
}
const BV v1286=x_op; (void)v1286;
const BV v1287=bt("&&"); (void)v1287;
const BV v1288=bb(b_cmp(v1286,v1287)==0); (void)v1288;
if(v1288.i){
const BV v1289=b_num("2"); (void)v1289;
return v1289;
}
const BV v1290=x_op; (void)v1290;
const BV v1291=bt("=="); (void)v1291;
const BV v1292=bb(b_cmp(v1290,v1291)==0); (void)v1292;
BV v1293=v1292;
if(!v1292.i){
const BV v1294=x_op; (void)v1294;
const BV v1295=bt("!="); (void)v1295;
const BV v1296=bb(b_cmp(v1294,v1295)==0); (void)v1296;
v1293=v1296;}
const BV v1297=v1293; (void)v1297;
if(v1297.i){
const BV v1298=b_num("3"); (void)v1298;
return v1298;
}
const BV v1299=x_op; (void)v1299;
const BV v1300=bt("<"); (void)v1300;
const BV v1301=bb(b_cmp(v1299,v1300)==0); (void)v1301;
BV v1302=v1301;
if(!v1301.i){
const BV v1303=x_op; (void)v1303;
const BV v1304=bt(">"); (void)v1304;
const BV v1305=bb(b_cmp(v1303,v1304)==0); (void)v1305;
v1302=v1305;}
const BV v1306=v1302; (void)v1306;
BV v1307=v1306;
if(!v1306.i){
const BV v1308=x_op; (void)v1308;
const BV v1309=bt("<="); (void)v1309;
const BV v1310=bb(b_cmp(v1308,v1309)==0); (void)v1310;
v1307=v1310;}
const BV v1311=v1307; (void)v1311;
BV v1312=v1311;
if(!v1311.i){
const BV v1313=x_op; (void)v1313;
const BV v1314=bt(">="); (void)v1314;
const BV v1315=bb(b_cmp(v1313,v1314)==0); (void)v1315;
v1312=v1315;}
const BV v1316=v1312; (void)v1316;
BV v1317=v1316;
if(!v1316.i){
const BV v1318=x_op; (void)v1318;
const BV v1319=bt(".."); (void)v1319;
const BV v1320=bb(b_cmp(v1318,v1319)==0); (void)v1320;
v1317=v1320;}
const BV v1321=v1317; (void)v1321;
if(v1321.i){
const BV v1322=b_num("4"); (void)v1322;
return v1322;
}
const BV v1323=x_op; (void)v1323;
const BV v1324=bt("|"); (void)v1324;
const BV v1325=bb(b_cmp(v1323,v1324)==0); (void)v1325;
if(v1325.i){
const BV v1326=b_num("5"); (void)v1326;
return v1326;
}
const BV v1327=x_op; (void)v1327;
const BV v1328=bt("^"); (void)v1328;
const BV v1329=bb(b_cmp(v1327,v1328)==0); (void)v1329;
if(v1329.i){
const BV v1330=b_num("6"); (void)v1330;
return v1330;
}
const BV v1331=x_op; (void)v1331;
const BV v1332=bt("&"); (void)v1332;
const BV v1333=bb(b_cmp(v1331,v1332)==0); (void)v1333;
if(v1333.i){
const BV v1334=b_num("7"); (void)v1334;
return v1334;
}
const BV v1335=x_op; (void)v1335;
const BV v1336=bt("<<"); (void)v1336;
const BV v1337=bb(b_cmp(v1335,v1336)==0); (void)v1337;
BV v1338=v1337;
if(!v1337.i){
const BV v1339=x_op; (void)v1339;
const BV v1340=bt(">>"); (void)v1340;
const BV v1341=bb(b_cmp(v1339,v1340)==0); (void)v1341;
v1338=v1341;}
const BV v1342=v1338; (void)v1342;
if(v1342.i){
const BV v1343=b_num("8"); (void)v1343;
return v1343;
}
const BV v1344=x_op; (void)v1344;
const BV v1345=bt("+"); (void)v1345;
const BV v1346=bb(b_cmp(v1344,v1345)==0); (void)v1346;
BV v1347=v1346;
if(!v1346.i){
const BV v1348=x_op; (void)v1348;
const BV v1349=bt("-"); (void)v1349;
const BV v1350=bb(b_cmp(v1348,v1349)==0); (void)v1350;
v1347=v1350;}
const BV v1351=v1347; (void)v1351;
if(v1351.i){
const BV v1352=b_num("9"); (void)v1352;
return v1352;
}
const BV v1353=x_op; (void)v1353;
const BV v1354=bt("*"); (void)v1354;
const BV v1355=bb(b_cmp(v1353,v1354)==0); (void)v1355;
BV v1356=v1355;
if(!v1355.i){
const BV v1357=x_op; (void)v1357;
const BV v1358=bt("/"); (void)v1358;
const BV v1359=bb(b_cmp(v1357,v1358)==0); (void)v1359;
v1356=v1359;}
const BV v1360=v1356; (void)v1360;
BV v1361=v1360;
if(!v1360.i){
const BV v1362=x_op; (void)v1362;
const BV v1363=bt("%"); (void)v1363;
const BV v1364=bb(b_cmp(v1362,v1363)==0); (void)v1364;
v1361=v1364;}
const BV v1365=v1361; (void)v1365;
if(v1365.i){
const BV v1366=b_num("10"); (void)v1366;
return v1366;
}
const BV v1367=b_num("1"); (void)v1367;
const BV v1368=bi((int32_t)(0u-(uint32_t)v1367.i)); (void)v1368;
return v1368;
return bi(0);}
BV f_expr(BV x_input, BV x_least){
(void)x_input;
(void)x_least;
const BV v1369=x_input; (void)v1369;
const BV v1370=b_field(v1369,3); (void)v1370;
const BV v1371=b_num("0"); (void)v1371;
const BV v1372=bb(b_cmp(v1370,v1371)<=0); (void)v1372;
if(v1372.i){
const BV v1373=x_input; (void)v1373;
const BV v1374=f_fail(v1373); (void)v1374;
return v1374;
}
const BV v1375=x_input; (void)v1375;
const BV v1376=f_primary(v1375); (void)v1376;
BV x_s=v1376; (void)x_s;
const BV v1377=x_s; (void)v1377;
const BV v1378=b_field(v1377,13); (void)v1378;
const BV v1379=bt("ComptimeExpr"); (void)v1379;
const BV v1380=bb(b_cmp(v1378,v1379)!=0); (void)v1380;
if(v1380.i){
const BV v1381=x_s; (void)v1381;
const BV v1382=f_postfix(v1381); (void)v1382;
x_s=v1382;
}
for(;;){
const BV v1383=x_s; (void)v1383;
const BV v1384=b_field(v1383,7); (void)v1384;
const BV v1385=b_num("0"); (void)v1385;
const BV v1386=bb(b_cmp(v1384,v1385)==0); (void)v1386;
BV v1387=v1386;
if(v1386.i){
const BV v1388=x_s; (void)v1388;
const BV v1389=b_field(v1388,4); (void)v1389;
const BV v1390=f_power(v1389); (void)v1390;
const BV v1391=x_least; (void)v1391;
const BV v1392=bb(b_cmp(v1390,v1391)>=0); (void)v1392;
v1387=v1392;}
const BV v1393=v1387; (void)v1393;
if(!v1393.i)break;
const BV v1394=x_s; (void)v1394;
const BV v1395=b_field(v1394,4); (void)v1395;
BV x_op=v1395; (void)x_op;
const BV v1396=x_s; (void)v1396;
const BV v1397=b_field(v1396,12); (void)v1397;
BV x_lhs=v1397; (void)x_lhs;
const BV v1398=x_s; (void)v1398;
const BV v1399=f_advance(v1398); (void)v1399;
const BV v1400=x_op; (void)v1400;
const BV v1401=f_power(v1400); (void)v1401;
const BV v1402=b_num("1"); (void)v1402;
const BV v1403=bi((int32_t)((uint32_t)v1401.i+(uint32_t)v1402.i)); (void)v1403;
const BV v1404=f_expr(v1399, v1403); (void)v1404;
x_s=v1404;
const BV v1405=x_op; (void)v1405;
const BV v1406=bt(".."); (void)v1406;
const BV v1407=bb(b_cmp(v1405,v1406)==0); (void)v1407;
if(v1407.i){
const BV v1408=x_s; (void)v1408;
const BV v1409=bt("RangeExpr"); (void)v1409;
const BV v1410=x_lhs; (void)v1410;
const BV v1411=bt(" "); (void)v1411;
const BV v1412=b_concat(v1410,v1411); (void)v1412;
const BV v1413=x_s; (void)v1413;
const BV v1414=b_field(v1413,12); (void)v1414;
const BV v1415=b_concat(v1412,v1414); (void)v1415;
const BV v1416=f_makeNode(v1408, v1409, v1415); (void)v1416;
x_s=v1416;
}else{
const BV v1417=x_s; (void)v1417;
const BV v1418=bt("BinaryExpr"); (void)v1418;
const BV v1419=x_lhs; (void)v1419;
const BV v1420=bt(" "); (void)v1420;
const BV v1421=b_concat(v1419,v1420); (void)v1421;
const BV v1422=x_op; (void)v1422;
const BV v1423=b_concat(v1421,v1422); (void)v1423;
const BV v1424=bt(" "); (void)v1424;
const BV v1425=b_concat(v1423,v1424); (void)v1425;
const BV v1426=x_s; (void)v1426;
const BV v1427=b_field(v1426,12); (void)v1427;
const BV v1428=b_concat(v1425,v1427); (void)v1428;
const BV v1429=f_makeNode(v1417, v1418, v1428); (void)v1429;
x_s=v1429;
}
}
const BV v1430=x_s; (void)v1430;
return v1430;
return bi(0);}
BV f_singleExpr(BV x_input){
(void)x_input;
const BV v1431=x_input; (void)v1431;
const BV v1432=bt("{"); (void)v1432;
const BV v1433=f_need(v1431, v1432); (void)v1433;
const BV v1434=f_skipEnds(v1433); (void)v1434;
const BV v1435=b_num("0"); (void)v1435;
const BV v1436=f_expr(v1434, v1435); (void)v1436;
BV x_s=v1436; (void)x_s;
const BV v1437=x_s; (void)v1437;
const BV v1438=f_skipEnds(v1437); (void)v1438;
const BV v1439=bt("}"); (void)v1439;
const BV v1440=f_need(v1438, v1439); (void)v1440;
return v1440;
return bi(0);}
BV f_sequence(BV x_input, BV x_closer, BV x_tupleMode){
(void)x_input;
(void)x_closer;
(void)x_tupleMode;
const BV v1441=x_input; (void)v1441;
const BV v1442=f_advance(v1441); (void)v1442;
BV x_s=v1442; (void)x_s;
const BV v1443=bt(""); (void)v1443;
BV x_body=v1443; (void)x_body;
const BV v1444=x_s; (void)v1444;
const BV v1445=b_field(v1444,4); (void)v1445;
const BV v1446=x_closer; (void)v1446;
const BV v1447=bb(b_cmp(v1445,v1446)!=0); (void)v1447;
if(v1447.i){
for(;;){
const BV v1448=x_s; (void)v1448;
const BV v1449=b_field(v1448,7); (void)v1449;
const BV v1450=b_num("0"); (void)v1450;
const BV v1451=bb(b_cmp(v1449,v1450)==0); (void)v1451;
if(!v1451.i)break;
const BV v1452=x_s; (void)v1452;
const BV v1453=b_num("0"); (void)v1453;
const BV v1454=f_expr(v1452, v1453); (void)v1454;
x_s=v1454;
const BV v1455=x_tupleMode; (void)v1455;
BV v1456=v1455;
if(v1455.i){
const BV v1457=x_body; (void)v1457;
const BV v1458=bt(""); (void)v1458;
const BV v1459=bb(b_cmp(v1457,v1458)==0); (void)v1459;
v1456=v1459;}
const BV v1460=v1456; (void)v1460;
BV v1461=v1460;
if(v1460.i){
const BV v1462=x_s; (void)v1462;
const BV v1463=b_field(v1462,4); (void)v1463;
const BV v1464=bt(")"); (void)v1464;
const BV v1465=bb(b_cmp(v1463,v1464)==0); (void)v1465;
v1461=v1465;}
const BV v1466=v1461; (void)v1466;
if(v1466.i){
const BV v1467=x_s; (void)v1467;
const BV v1468=f_advance(v1467); (void)v1468;
return v1468;
}
const BV v1469=x_body; (void)v1469;
const BV v1470=bt(" "); (void)v1470;
const BV v1471=b_concat(v1469,v1470); (void)v1471;
const BV v1472=x_s; (void)v1472;
const BV v1473=b_field(v1472,12); (void)v1473;
const BV v1474=b_concat(v1471,v1473); (void)v1474;
x_body=v1474;
const BV v1475=x_s; (void)v1475;
const BV v1476=b_field(v1475,4); (void)v1476;
const BV v1477=bt(","); (void)v1477;
const BV v1478=bb(b_cmp(v1476,v1477)!=0); (void)v1478;
if(v1478.i){
break;
}
const BV v1479=x_s; (void)v1479;
const BV v1480=f_advance(v1479); (void)v1480;
x_s=v1480;
const BV v1481=x_tupleMode; (void)v1481;
BV v1482=v1481;
if(v1481.i){
const BV v1483=x_s; (void)v1483;
const BV v1484=b_field(v1483,4); (void)v1484;
const BV v1485=x_closer; (void)v1485;
const BV v1486=bb(b_cmp(v1484,v1485)==0); (void)v1486;
v1482=v1486;}
const BV v1487=v1482; (void)v1487;
if(v1487.i){
break;
}
}
}
const BV v1488=x_s; (void)v1488;
const BV v1489=x_closer; (void)v1489;
const BV v1490=f_need(v1488, v1489); (void)v1490;
x_s=v1490;
const BV v1491=x_tupleMode; (void)v1491;
if(v1491.i){
const BV v1492=x_s; (void)v1492;
const BV v1493=bt("TupleLiteral"); (void)v1493;
const BV v1494=bt("("); (void)v1494;
const BV v1495=x_body; (void)v1495;
const BV v1496=b_concat(v1494,v1495); (void)v1496;
const BV v1497=bt(")"); (void)v1497;
const BV v1498=b_concat(v1496,v1497); (void)v1498;
const BV v1499=f_makeNode(v1492, v1493, v1498); (void)v1499;
return v1499;
}
const BV v1500=x_s; (void)v1500;
const BV v1501=x_body; (void)v1501;
const BV v1502=f_listNode(v1500, v1501); (void)v1502;
return v1502;
return bi(0);}
BV f_primary(BV x_input){
(void)x_input;
const BV v1503=x_input; (void)v1503;
const BV v1504=b_field(v1503,4); (void)v1504;
BV x_w=v1504; (void)x_w;
const BV v1505=x_input; (void)v1505;
const BV v1506=f_advance(v1505); (void)v1506;
BV x_s=v1506; (void)x_s;
const BV v1507=x_input; (void)v1507;
const BV v1508=b_field(v1507,3); (void)v1508;
const BV v1509=b_num("2"); (void)v1509;
const BV v1510=bb(b_cmp(v1508,v1509)==0); (void)v1510;
if(v1510.i){
const BV v1511=x_w; (void)v1511;
const BV v1512=b_num("1"); (void)v1512;
const BV v1513=b_text_byte_at(v1511, v1512); (void)v1513;
BV x_second=v1513; (void)x_second;
const BV v1514=x_second; (void)v1514;
const BV v1515=b_num("120"); (void)v1515;
const BV v1516=bb(b_cmp(v1514,v1515)!=0); (void)v1516;
BV v1517=v1516;
if(v1516.i){
const BV v1518=x_second; (void)v1518;
const BV v1519=b_num("88"); (void)v1519;
const BV v1520=bb(b_cmp(v1518,v1519)!=0); (void)v1520;
v1517=v1520;}
const BV v1521=v1517; (void)v1521;
BV v1522=v1521;
if(v1521.i){
const BV v1523=x_w; (void)v1523;
const BV v1524=bt("."); (void)v1524;
const BV v1525=b_text_contains(v1523, v1524); (void)v1525;
BV v1526=v1525;
if(!v1525.i){
const BV v1527=x_w; (void)v1527;
const BV v1528=bt("e"); (void)v1528;
const BV v1529=b_text_contains(v1527, v1528); (void)v1529;
v1526=v1529;}
const BV v1530=v1526; (void)v1530;
BV v1531=v1530;
if(!v1530.i){
const BV v1532=x_w; (void)v1532;
const BV v1533=bt("E"); (void)v1533;
const BV v1534=b_text_contains(v1532, v1533); (void)v1534;
v1531=v1534;}
const BV v1535=v1531; (void)v1535;
v1522=v1535;}
const BV v1536=v1522; (void)v1536;
if(v1536.i){
const BV v1537=x_s; (void)v1537;
const BV v1538=bt("FloatLiteral"); (void)v1538;
const BV v1539=x_w; (void)v1539;
const BV v1540=f_makeNode(v1537, v1538, v1539); (void)v1540;
return v1540;
}
const BV v1541=x_s; (void)v1541;
const BV v1542=bt("IntLiteral"); (void)v1542;
const BV v1543=x_w; (void)v1543;
const BV v1544=f_makeNode(v1541, v1542, v1543); (void)v1544;
return v1544;
}
const BV v1545=x_input; (void)v1545;
const BV v1546=b_field(v1545,3); (void)v1546;
const BV v1547=b_num("3"); (void)v1547;
const BV v1548=bb(b_cmp(v1546,v1547)==0); (void)v1548;
if(v1548.i){
const BV v1549=x_w; (void)v1549;
const BV v1550=b_num("0"); (void)v1550;
const BV v1551=b_text_byte_at(v1549, v1550); (void)v1551;
const BV v1552=b_num("39"); (void)v1552;
const BV v1553=bb(b_cmp(v1551,v1552)==0); (void)v1553;
if(v1553.i){
const BV v1554=x_s; (void)v1554;
const BV v1555=bt("CharLiteral"); (void)v1555;
const BV v1556=x_w; (void)v1556;
const BV v1557=f_makeNode(v1554, v1555, v1556); (void)v1557;
return v1557;
}
const BV v1558=x_s; (void)v1558;
const BV v1559=bt("StringLiteral"); (void)v1559;
const BV v1560=x_w; (void)v1560;
const BV v1561=f_makeNode(v1558, v1559, v1560); (void)v1561;
return v1561;
}
const BV v1562=x_w; (void)v1562;
const BV v1563=bt("true"); (void)v1563;
const BV v1564=bb(b_cmp(v1562,v1563)==0); (void)v1564;
BV v1565=v1564;
if(!v1564.i){
const BV v1566=x_w; (void)v1566;
const BV v1567=bt("false"); (void)v1567;
const BV v1568=bb(b_cmp(v1566,v1567)==0); (void)v1568;
v1565=v1568;}
const BV v1569=v1565; (void)v1569;
if(v1569.i){
const BV v1570=x_s; (void)v1570;
const BV v1571=bt("BoolLiteral"); (void)v1571;
const BV v1572=x_w; (void)v1572;
const BV v1573=f_makeNode(v1570, v1571, v1572); (void)v1573;
return v1573;
}
const BV v1574=x_input; (void)v1574;
const BV v1575=b_field(v1574,3); (void)v1575;
const BV v1576=b_num("1"); (void)v1576;
const BV v1577=bb(b_cmp(v1575,v1576)==0); (void)v1577;
BV v1578=v1577;
if(!v1577.i){
const BV v1579=x_w; (void)v1579;
const BV v1580=bt("channel"); (void)v1580;
const BV v1581=bb(b_cmp(v1579,v1580)==0); (void)v1581;
v1578=v1581;}
const BV v1582=v1578; (void)v1582;
BV v1583=v1582;
if(!v1582.i){
const BV v1584=x_w; (void)v1584;
const BV v1585=bt("send"); (void)v1585;
const BV v1586=bb(b_cmp(v1584,v1585)==0); (void)v1586;
v1583=v1586;}
const BV v1587=v1583; (void)v1587;
BV v1588=v1587;
if(!v1587.i){
const BV v1589=x_w; (void)v1589;
const BV v1590=bt("recv"); (void)v1590;
const BV v1591=bb(b_cmp(v1589,v1590)==0); (void)v1591;
v1588=v1591;}
const BV v1592=v1588; (void)v1592;
BV v1593=v1592;
if(!v1592.i){
const BV v1594=x_w; (void)v1594;
const BV v1595=bt("select"); (void)v1595;
const BV v1596=bb(b_cmp(v1594,v1595)==0); (void)v1596;
v1593=v1596;}
const BV v1597=v1593; (void)v1597;
if(v1597.i){
const BV v1598=x_s; (void)v1598;
const BV v1599=bt("NameExpr"); (void)v1599;
const BV v1600=x_w; (void)v1600;
const BV v1601=f_makeNode(v1598, v1599, v1600); (void)v1601;
return v1601;
}
const BV v1602=x_w; (void)v1602;
const BV v1603=bt("("); (void)v1603;
const BV v1604=bb(b_cmp(v1602,v1603)==0); (void)v1604;
if(v1604.i){
const BV v1605=x_input; (void)v1605;
const BV v1606=bt(")"); (void)v1606;
const BV v1607=bb(1); (void)v1607;
const BV v1608=f_sequence(v1605, v1606, v1607); (void)v1608;
return v1608;
}
const BV v1609=x_w; (void)v1609;
const BV v1610=bt("["); (void)v1610;
const BV v1611=bb(b_cmp(v1609,v1610)==0); (void)v1611;
if(v1611.i){
const BV v1612=x_input; (void)v1612;
const BV v1613=bt("]"); (void)v1613;
const BV v1614=bb(0); (void)v1614;
const BV v1615=f_sequence(v1612, v1613, v1614); (void)v1615;
x_s=v1615;
const BV v1616=x_s; (void)v1616;
const BV v1617=bt("ArrayLiteral"); (void)v1617;
const BV v1618=x_s; (void)v1618;
const BV v1619=b_field(v1618,12); (void)v1619;
const BV v1620=f_makeNode(v1616, v1617, v1619); (void)v1620;
return v1620;
}
const BV v1621=x_w; (void)v1621;
const BV v1622=bt("if"); (void)v1622;
const BV v1623=bb(b_cmp(v1621,v1622)==0); (void)v1623;
if(v1623.i){
const BV v1624=x_s; (void)v1624;
const BV v1625=b_num("0"); (void)v1625;
const BV v1626=f_expr(v1624, v1625); (void)v1626;
x_s=v1626;
const BV v1627=x_s; (void)v1627;
const BV v1628=b_field(v1627,12); (void)v1628;
BV x_condition=v1628; (void)x_condition;
const BV v1629=x_s; (void)v1629;
const BV v1630=f_singleExpr(v1629); (void)v1630;
x_s=v1630;
const BV v1631=x_s; (void)v1631;
const BV v1632=b_field(v1631,12); (void)v1632;
BV x_yes=v1632; (void)x_yes;
const BV v1633=x_s; (void)v1633;
const BV v1634=f_skipEnds(v1633); (void)v1634;
const BV v1635=bt("else"); (void)v1635;
const BV v1636=f_need(v1634, v1635); (void)v1636;
const BV v1637=f_singleExpr(v1636); (void)v1637;
x_s=v1637;
const BV v1638=x_s; (void)v1638;
const BV v1639=bt("IfExpr"); (void)v1639;
const BV v1640=x_condition; (void)v1640;
const BV v1641=bt(" "); (void)v1641;
const BV v1642=b_concat(v1640,v1641); (void)v1642;
const BV v1643=x_yes; (void)v1643;
const BV v1644=b_concat(v1642,v1643); (void)v1644;
const BV v1645=bt(" "); (void)v1645;
const BV v1646=b_concat(v1644,v1645); (void)v1646;
const BV v1647=x_s; (void)v1647;
const BV v1648=b_field(v1647,12); (void)v1648;
const BV v1649=b_concat(v1646,v1648); (void)v1649;
const BV v1650=f_makeNode(v1638, v1639, v1649); (void)v1650;
return v1650;
}
const BV v1651=x_w; (void)v1651;
const BV v1652=bt("match"); (void)v1652;
const BV v1653=bb(b_cmp(v1651,v1652)==0); (void)v1653;
if(v1653.i){
const BV v1654=x_s; (void)v1654;
const BV v1655=bb(1); (void)v1655;
const BV v1656=f_patterns(v1654, v1655); (void)v1656;
return v1656;
}
const BV v1657=x_w; (void)v1657;
const BV v1658=bt("fn"); (void)v1658;
const BV v1659=bb(b_cmp(v1657,v1658)==0); (void)v1659;
if(v1659.i){
const BV v1660=x_s; (void)v1660;
const BV v1661=bb(1); (void)v1661;
const BV v1662=f_params(v1660, v1661); (void)v1662;
x_s=v1662;
const BV v1663=x_s; (void)v1663;
const BV v1664=b_field(v1663,12); (void)v1664;
BV x_arguments=v1664; (void)x_arguments;
const BV v1665=bt("~"); (void)v1665;
BV x_result=v1665; (void)x_result;
const BV v1666=x_s; (void)v1666;
const BV v1667=b_field(v1666,4); (void)v1667;
const BV v1668=bt("->"); (void)v1668;
const BV v1669=bb(b_cmp(v1667,v1668)==0); (void)v1669;
if(v1669.i){
const BV v1670=x_s; (void)v1670;
const BV v1671=f_advance(v1670); (void)v1671;
const BV v1672=f_typeNode(v1671); (void)v1672;
x_s=v1672;
const BV v1673=x_s; (void)v1673;
const BV v1674=b_field(v1673,12); (void)v1674;
x_result=v1674;
}
const BV v1675=x_s; (void)v1675;
const BV v1676=f_parseBlock(v1675); (void)v1676;
x_s=v1676;
const BV v1677=x_s; (void)v1677;
const BV v1678=bt("LambdaExpr"); (void)v1678;
const BV v1679=x_arguments; (void)v1679;
const BV v1680=bt(" "); (void)v1680;
const BV v1681=b_concat(v1679,v1680); (void)v1681;
const BV v1682=x_result; (void)v1682;
const BV v1683=b_concat(v1681,v1682); (void)v1683;
const BV v1684=bt(" "); (void)v1684;
const BV v1685=b_concat(v1683,v1684); (void)v1685;
const BV v1686=x_s; (void)v1686;
const BV v1687=b_field(v1686,12); (void)v1687;
const BV v1688=b_concat(v1685,v1687); (void)v1688;
const BV v1689=f_makeNode(v1677, v1678, v1688); (void)v1689;
return v1689;
}
const BV v1690=x_w; (void)v1690;
const BV v1691=bt("async"); (void)v1691;
const BV v1692=bb(b_cmp(v1690,v1691)==0); (void)v1692;
if(v1692.i){
const BV v1693=x_s; (void)v1693;
const BV v1694=f_parseBlock(v1693); (void)v1694;
x_s=v1694;
const BV v1695=x_s; (void)v1695;
const BV v1696=bt("AsyncExpr"); (void)v1696;
const BV v1697=x_s; (void)v1697;
const BV v1698=b_field(v1697,12); (void)v1698;
const BV v1699=f_makeNode(v1695, v1696, v1698); (void)v1699;
return v1699;
}
const BV v1700=x_w; (void)v1700;
const BV v1701=bt("&"); (void)v1701;
const BV v1702=bb(b_cmp(v1700,v1701)==0); (void)v1702;
if(v1702.i){
const BV v1703=x_s; (void)v1703;
const BV v1704=b_field(v1703,4); (void)v1704;
const BV v1705=bt("mut"); (void)v1705;
const BV v1706=bb(b_cmp(v1704,v1705)==0); (void)v1706;
BV x_writable=v1706; (void)x_writable;
const BV v1707=x_writable; (void)v1707;
if(v1707.i){
const BV v1708=x_s; (void)v1708;
const BV v1709=f_advance(v1708); (void)v1709;
x_s=v1709;
}
const BV v1710=x_s; (void)v1710;
const BV v1711=b_num("11"); (void)v1711;
const BV v1712=f_expr(v1710, v1711); (void)v1712;
x_s=v1712;
const BV v1713=x_s; (void)v1713;
const BV v1714=bt("BorrowExpr"); (void)v1714;
const BV v1715=x_s; (void)v1715;
const BV v1716=b_field(v1715,12); (void)v1716;
const BV v1717=bt(" "); (void)v1717;
const BV v1718=b_concat(v1716,v1717); (void)v1718;
const BV v1719=x_writable; (void)v1719;
const BV v1720=f_truth(v1719); (void)v1720;
const BV v1721=b_concat(v1718,v1720); (void)v1721;
const BV v1722=f_makeNode(v1713, v1714, v1721); (void)v1722;
return v1722;
}
const BV v1723=x_w; (void)v1723;
const BV v1724=bt("*"); (void)v1724;
const BV v1725=bb(b_cmp(v1723,v1724)==0); (void)v1725;
BV v1726=v1725;
if(!v1725.i){
const BV v1727=x_w; (void)v1727;
const BV v1728=bt("-"); (void)v1728;
const BV v1729=bb(b_cmp(v1727,v1728)==0); (void)v1729;
v1726=v1729;}
const BV v1730=v1726; (void)v1730;
BV v1731=v1730;
if(!v1730.i){
const BV v1732=x_w; (void)v1732;
const BV v1733=bt("!"); (void)v1733;
const BV v1734=bb(b_cmp(v1732,v1733)==0); (void)v1734;
v1731=v1734;}
const BV v1735=v1731; (void)v1735;
BV v1736=v1735;
if(!v1735.i){
const BV v1737=x_w; (void)v1737;
const BV v1738=bt("await"); (void)v1738;
const BV v1739=bb(b_cmp(v1737,v1738)==0); (void)v1739;
v1736=v1739;}
const BV v1740=v1736; (void)v1740;
BV v1741=v1740;
if(!v1740.i){
const BV v1742=x_w; (void)v1742;
const BV v1743=bt("comptime"); (void)v1743;
const BV v1744=bb(b_cmp(v1742,v1743)==0); (void)v1744;
v1741=v1744;}
const BV v1745=v1741; (void)v1745;
if(v1745.i){
const BV v1746=x_s; (void)v1746;
const BV v1747=b_num("11"); (void)v1747;
const BV v1748=f_expr(v1746, v1747); (void)v1748;
x_s=v1748;
const BV v1749=x_w; (void)v1749;
const BV v1750=bt("*"); (void)v1750;
const BV v1751=bb(b_cmp(v1749,v1750)==0); (void)v1751;
if(v1751.i){
const BV v1752=x_s; (void)v1752;
const BV v1753=bt("DerefExpr"); (void)v1753;
const BV v1754=x_s; (void)v1754;
const BV v1755=b_field(v1754,12); (void)v1755;
const BV v1756=f_makeNode(v1752, v1753, v1755); (void)v1756;
return v1756;
}
const BV v1757=x_w; (void)v1757;
const BV v1758=bt("await"); (void)v1758;
const BV v1759=bb(b_cmp(v1757,v1758)==0); (void)v1759;
if(v1759.i){
const BV v1760=x_s; (void)v1760;
const BV v1761=bt("AwaitExpr"); (void)v1761;
const BV v1762=x_s; (void)v1762;
const BV v1763=b_field(v1762,12); (void)v1763;
const BV v1764=f_makeNode(v1760, v1761, v1763); (void)v1764;
return v1764;
}
const BV v1765=x_w; (void)v1765;
const BV v1766=bt("comptime"); (void)v1766;
const BV v1767=bb(b_cmp(v1765,v1766)==0); (void)v1767;
if(v1767.i){
const BV v1768=x_s; (void)v1768;
const BV v1769=bt("ComptimeExpr"); (void)v1769;
const BV v1770=x_s; (void)v1770;
const BV v1771=b_field(v1770,12); (void)v1771;
const BV v1772=f_makeNode(v1768, v1769, v1771); (void)v1772;
return v1772;
}
const BV v1773=x_s; (void)v1773;
const BV v1774=bt("UnaryExpr"); (void)v1774;
const BV v1775=x_w; (void)v1775;
const BV v1776=bt(" "); (void)v1776;
const BV v1777=b_concat(v1775,v1776); (void)v1777;
const BV v1778=x_s; (void)v1778;
const BV v1779=b_field(v1778,12); (void)v1779;
const BV v1780=b_concat(v1777,v1779); (void)v1780;
const BV v1781=f_makeNode(v1773, v1774, v1780); (void)v1781;
return v1781;
}
const BV v1782=x_input; (void)v1782;
const BV v1783=f_fail(v1782); (void)v1783;
return v1783;
return bi(0);}
BV f_fieldsAhead(BV x_s){
(void)x_s;
const BV v1784=x_s; (void)v1784;
const BV v1785=b_field(v1784,0); (void)v1785;
const BV v1786=x_s; (void)v1786;
const BV v1787=b_field(v1786,1); (void)v1787;
const BV v1788=x_s; (void)v1788;
const BV v1789=b_field(v1788,2); (void)v1789;
const BV v1790=f_scan(v1785, v1787, v1789); (void)v1790;
BV x_t=v1790; (void)x_t;
const BV v1791=x_t; (void)v1791;
const BV v1792=b_field(v1791,0); (void)v1792;
const BV v1793=b_num("1"); (void)v1793;
const BV v1794=bb(b_cmp(v1792,v1793)!=0); (void)v1794;
if(v1794.i){
const BV v1795=bb(0); (void)v1795;
return v1795;
}
const BV v1796=x_s; (void)v1796;
const BV v1797=b_field(v1796,0); (void)v1797;
const BV v1798=x_t; (void)v1798;
const BV v1799=b_field(v1798,2); (void)v1799;
const BV v1800=x_t; (void)v1800;
const BV v1801=b_field(v1800,4); (void)v1801;
const BV v1802=f_scan(v1797, v1799, v1801); (void)v1802;
BV x_u=v1802; (void)x_u;
const BV v1803=x_u; (void)v1803;
const BV v1804=b_field(v1803,1); (void)v1804;
const BV v1805=bt(":"); (void)v1805;
const BV v1806=bb(b_cmp(v1804,v1805)==0); (void)v1806;
return v1806;
return bi(0);}
BV f_literal(BV x_input){
(void)x_input;
const BV v1807=x_input; (void)v1807;
const BV v1808=b_field(v1807,14); (void)v1808;
BV x_title=v1808; (void)x_title;
const BV v1809=x_input; (void)v1809;
const BV v1810=f_advance(v1809); (void)v1810;
const BV v1811=f_skipEnds(v1810); (void)v1811;
BV x_s=v1811; (void)x_s;
const BV v1812=bt(""); (void)v1812;
BV x_body=v1812; (void)x_body;
for(;;){
const BV v1813=x_s; (void)v1813;
const BV v1814=b_field(v1813,7); (void)v1814;
const BV v1815=b_num("0"); (void)v1815;
const BV v1816=bb(b_cmp(v1814,v1815)==0); (void)v1816;
BV v1817=v1816;
if(v1816.i){
const BV v1818=x_s; (void)v1818;
const BV v1819=b_field(v1818,4); (void)v1819;
const BV v1820=bt("}"); (void)v1820;
const BV v1821=bb(b_cmp(v1819,v1820)!=0); (void)v1821;
v1817=v1821;}
const BV v1822=v1817; (void)v1822;
if(!v1822.i)break;
const BV v1823=x_s; (void)v1823;
const BV v1824=b_field(v1823,4); (void)v1824;
BV x_key=v1824; (void)x_key;
const BV v1825=x_title; (void)v1825;
const BV v1826=bt("Map"); (void)v1826;
const BV v1827=bb(b_cmp(v1825,v1826)==0); (void)v1827;
if(v1827.i){
const BV v1828=x_s; (void)v1828;
const BV v1829=b_num("0"); (void)v1829;
const BV v1830=f_expr(v1828, v1829); (void)v1830;
x_s=v1830;
const BV v1831=x_s; (void)v1831;
const BV v1832=b_field(v1831,12); (void)v1832;
x_key=v1832;
}else{
const BV v1833=x_s; (void)v1833;
const BV v1834=f_nameToken(v1833); (void)v1834;
x_s=v1834;
}
const BV v1835=x_s; (void)v1835;
const BV v1836=bt(":"); (void)v1836;
const BV v1837=f_need(v1835, v1836); (void)v1837;
const BV v1838=b_num("0"); (void)v1838;
const BV v1839=f_expr(v1837, v1838); (void)v1839;
x_s=v1839;
const BV v1840=x_body; (void)v1840;
const BV v1841=bt(" ("); (void)v1841;
const BV v1842=b_concat(v1840,v1841); (void)v1842;
const BV v1843=x_key; (void)v1843;
const BV v1844=b_concat(v1842,v1843); (void)v1844;
const BV v1845=bt(" "); (void)v1845;
const BV v1846=b_concat(v1844,v1845); (void)v1846;
const BV v1847=x_s; (void)v1847;
const BV v1848=b_field(v1847,12); (void)v1848;
const BV v1849=b_concat(v1846,v1848); (void)v1849;
const BV v1850=bt(")"); (void)v1850;
const BV v1851=b_concat(v1849,v1850); (void)v1851;
x_body=v1851;
const BV v1852=x_s; (void)v1852;
const BV v1853=b_field(v1852,4); (void)v1853;
const BV v1854=bt(","); (void)v1854;
const BV v1855=bb(b_cmp(v1853,v1854)==0); (void)v1855;
if(v1855.i){
const BV v1856=x_s; (void)v1856;
const BV v1857=f_advance(v1856); (void)v1857;
x_s=v1857;
}
const BV v1858=x_s; (void)v1858;
const BV v1859=f_skipEnds(v1858); (void)v1859;
x_s=v1859;
}
const BV v1860=x_s; (void)v1860;
const BV v1861=bt("}"); (void)v1861;
const BV v1862=f_need(v1860, v1861); (void)v1862;
x_s=v1862;
const BV v1863=x_title; (void)v1863;
const BV v1864=bt("Map"); (void)v1864;
const BV v1865=bb(b_cmp(v1863,v1864)==0); (void)v1865;
if(v1865.i){
const BV v1866=x_s; (void)v1866;
const BV v1867=bt("MapLiteral"); (void)v1867;
const BV v1868=bt("("); (void)v1868;
const BV v1869=x_body; (void)v1869;
const BV v1870=b_concat(v1868,v1869); (void)v1870;
const BV v1871=bt(")"); (void)v1871;
const BV v1872=b_concat(v1870,v1871); (void)v1872;
const BV v1873=f_makeNode(v1866, v1867, v1872); (void)v1873;
return v1873;
}
const BV v1874=x_s; (void)v1874;
const BV v1875=bt("RecordLiteral"); (void)v1875;
const BV v1876=x_title; (void)v1876;
const BV v1877=bt(" ("); (void)v1877;
const BV v1878=b_concat(v1876,v1877); (void)v1878;
const BV v1879=x_body; (void)v1879;
const BV v1880=b_concat(v1878,v1879); (void)v1880;
const BV v1881=bt(")"); (void)v1881;
const BV v1882=b_concat(v1880,v1881); (void)v1882;
const BV v1883=f_makeNode(v1874, v1875, v1882); (void)v1883;
return v1883;
return bi(0);}
BV f_postfix(BV x_input){
(void)x_input;
const BV v1884=x_input; (void)v1884;
BV x_s=v1884; (void)x_s;
for(;;){
const BV v1885=x_s; (void)v1885;
const BV v1886=b_field(v1885,7); (void)v1886;
const BV v1887=b_num("0"); (void)v1887;
const BV v1888=bb(b_cmp(v1886,v1887)==0); (void)v1888;
if(!v1888.i)break;
const BV v1889=x_s; (void)v1889;
const BV v1890=b_field(v1889,12); (void)v1890;
BV x_base=v1890; (void)x_base;
const BV v1891=x_s; (void)v1891;
const BV v1892=b_field(v1891,4); (void)v1892;
const BV v1893=bt("("); (void)v1893;
const BV v1894=bb(b_cmp(v1892,v1893)==0); (void)v1894;
if(v1894.i){
const BV v1895=x_s; (void)v1895;
const BV v1896=bt(")"); (void)v1896;
const BV v1897=bb(0); (void)v1897;
const BV v1898=f_sequence(v1895, v1896, v1897); (void)v1898;
x_s=v1898;
const BV v1899=x_s; (void)v1899;
const BV v1900=bt("CallExpr"); (void)v1900;
const BV v1901=x_base; (void)v1901;
const BV v1902=bt(" "); (void)v1902;
const BV v1903=b_concat(v1901,v1902); (void)v1903;
const BV v1904=x_s; (void)v1904;
const BV v1905=b_field(v1904,12); (void)v1905;
const BV v1906=b_concat(v1903,v1905); (void)v1906;
const BV v1907=f_makeNode(v1899, v1900, v1906); (void)v1907;
x_s=v1907;
}else{
const BV v1908=x_s; (void)v1908;
const BV v1909=b_field(v1908,4); (void)v1909;
const BV v1910=bt("["); (void)v1910;
const BV v1911=bb(b_cmp(v1909,v1910)==0); (void)v1911;
if(v1911.i){
const BV v1912=x_s; (void)v1912;
const BV v1913=f_advance(v1912); (void)v1913;
const BV v1914=b_num("0"); (void)v1914;
const BV v1915=f_expr(v1913, v1914); (void)v1915;
x_s=v1915;
const BV v1916=x_s; (void)v1916;
const BV v1917=bt("]"); (void)v1917;
const BV v1918=f_need(v1916, v1917); (void)v1918;
const BV v1919=bt("IndexExpr"); (void)v1919;
const BV v1920=x_base; (void)v1920;
const BV v1921=bt(" "); (void)v1921;
const BV v1922=b_concat(v1920,v1921); (void)v1922;
const BV v1923=x_s; (void)v1923;
const BV v1924=b_field(v1923,12); (void)v1924;
const BV v1925=b_concat(v1922,v1924); (void)v1925;
const BV v1926=f_makeNode(v1918, v1919, v1925); (void)v1926;
x_s=v1926;
}else{
const BV v1927=x_s; (void)v1927;
const BV v1928=b_field(v1927,4); (void)v1928;
const BV v1929=bt("."); (void)v1929;
const BV v1930=bb(b_cmp(v1928,v1929)==0); (void)v1930;
if(v1930.i){
const BV v1931=x_s; (void)v1931;
const BV v1932=f_advance(v1931); (void)v1932;
x_s=v1932;
const BV v1933=x_s; (void)v1933;
const BV v1934=b_field(v1933,4); (void)v1934;
BV x_field=v1934; (void)x_field;
const BV v1935=x_s; (void)v1935;
const BV v1936=f_nameToken(v1935); (void)v1936;
const BV v1937=bt("FieldExpr"); (void)v1937;
const BV v1938=x_base; (void)v1938;
const BV v1939=bt(" "); (void)v1939;
const BV v1940=b_concat(v1938,v1939); (void)v1940;
const BV v1941=x_field; (void)v1941;
const BV v1942=b_concat(v1940,v1941); (void)v1942;
const BV v1943=f_makeNode(v1936, v1937, v1942); (void)v1943;
x_s=v1943;
}else{
const BV v1944=x_s; (void)v1944;
const BV v1945=b_field(v1944,4); (void)v1945;
const BV v1946=bt("{"); (void)v1946;
const BV v1947=bb(b_cmp(v1945,v1946)==0); (void)v1947;
BV v1948=v1947;
if(v1947.i){
const BV v1949=x_s; (void)v1949;
const BV v1950=b_field(v1949,13); (void)v1950;
const BV v1951=bt("NameExpr"); (void)v1951;
const BV v1952=bb(b_cmp(v1950,v1951)==0); (void)v1952;
v1948=v1952;}
const BV v1953=v1948; (void)v1953;
BV v1954=v1953;
if(v1953.i){
const BV v1955=x_s; (void)v1955;
const BV v1956=b_field(v1955,14); (void)v1956;
const BV v1957=bt("Map"); (void)v1957;
const BV v1958=bb(b_cmp(v1956,v1957)==0); (void)v1958;
BV v1959=v1958;
if(!v1958.i){
const BV v1960=x_s; (void)v1960;
const BV v1961=f_fieldsAhead(v1960); (void)v1961;
v1959=v1961;}
const BV v1962=v1959; (void)v1962;
v1954=v1962;}
const BV v1963=v1954; (void)v1963;
if(v1963.i){
const BV v1964=x_s; (void)v1964;
const BV v1965=f_literal(v1964); (void)v1965;
x_s=v1965;
}else{
const BV v1966=x_s; (void)v1966;
const BV v1967=b_field(v1966,4); (void)v1967;
const BV v1968=bt("as"); (void)v1968;
const BV v1969=bb(b_cmp(v1967,v1968)==0); (void)v1969;
if(v1969.i){
const BV v1970=x_s; (void)v1970;
const BV v1971=f_advance(v1970); (void)v1971;
const BV v1972=f_typeNode(v1971); (void)v1972;
x_s=v1972;
const BV v1973=x_s; (void)v1973;
const BV v1974=bt("CastExpr"); (void)v1974;
const BV v1975=x_base; (void)v1975;
const BV v1976=bt(" "); (void)v1976;
const BV v1977=b_concat(v1975,v1976); (void)v1977;
const BV v1978=x_s; (void)v1978;
const BV v1979=b_field(v1978,12); (void)v1979;
const BV v1980=b_concat(v1977,v1979); (void)v1980;
const BV v1981=f_makeNode(v1973, v1974, v1980); (void)v1981;
x_s=v1981;
}else{
const BV v1982=x_s; (void)v1982;
const BV v1983=b_field(v1982,4); (void)v1983;
const BV v1984=bt("\?"); (void)v1984;
const BV v1985=bb(b_cmp(v1983,v1984)==0); (void)v1985;
if(v1985.i){
const BV v1986=x_s; (void)v1986;
const BV v1987=f_advance(v1986); (void)v1987;
const BV v1988=bt("TryExpr"); (void)v1988;
const BV v1989=x_base; (void)v1989;
const BV v1990=f_makeNode(v1987, v1988, v1989); (void)v1990;
x_s=v1990;
}else{
break;
}
}
}
}
}
}
}
const BV v1991=x_s; (void)v1991;
return v1991;
return bi(0);}
BV f_patterns(BV x_input, BV x_isExpr){
(void)x_input;
(void)x_isExpr;
const BV v1992=x_input; (void)v1992;
const BV v1993=b_num("0"); (void)v1993;
const BV v1994=f_expr(v1992, v1993); (void)v1994;
BV x_s=v1994; (void)x_s;
const BV v1995=x_s; (void)v1995;
const BV v1996=b_field(v1995,12); (void)v1996;
BV x_subject=v1996; (void)x_subject;
const BV v1997=x_s; (void)v1997;
const BV v1998=bt("{"); (void)v1998;
const BV v1999=f_need(v1997, v1998); (void)v1999;
const BV v2000=f_skipEnds(v1999); (void)v2000;
x_s=v2000;
const BV v2001=bt(""); (void)v2001;
BV x_arms=v2001; (void)x_arms;
const BV v2002=bt(""); (void)v2002;
BV x_bindings=v2002; (void)x_bindings;
for(;;){
const BV v2003=x_s; (void)v2003;
const BV v2004=b_field(v2003,7); (void)v2004;
const BV v2005=b_num("0"); (void)v2005;
const BV v2006=bb(b_cmp(v2004,v2005)==0); (void)v2006;
BV v2007=v2006;
if(v2006.i){
const BV v2008=x_s; (void)v2008;
const BV v2009=b_field(v2008,4); (void)v2009;
const BV v2010=bt("}"); (void)v2010;
const BV v2011=bb(b_cmp(v2009,v2010)!=0); (void)v2011;
v2007=v2011;}
const BV v2012=v2007; (void)v2012;
if(!v2012.i)break;
const BV v2013=x_s; (void)v2013;
const BV v2014=b_field(v2013,4); (void)v2014;
BV x_owner=v2014; (void)x_owner;
const BV v2015=x_s; (void)v2015;
const BV v2016=f_nameToken(v2015); (void)v2016;
x_s=v2016;
const BV v2017=bt("_"); (void)v2017;
BV x_variant=v2017; (void)x_variant;
const BV v2018=x_owner; (void)v2018;
const BV v2019=bt("_"); (void)v2019;
const BV v2020=bb(b_cmp(v2018,v2019)!=0); (void)v2020;
if(v2020.i){
const BV v2021=x_s; (void)v2021;
const BV v2022=bt("."); (void)v2022;
const BV v2023=f_need(v2021, v2022); (void)v2023;
x_s=v2023;
const BV v2024=x_s; (void)v2024;
const BV v2025=b_field(v2024,4); (void)v2025;
x_variant=v2025;
const BV v2026=x_s; (void)v2026;
const BV v2027=f_nameToken(v2026); (void)v2027;
x_s=v2027;
}
const BV v2028=bt("()"); (void)v2028;
BV x_captures=v2028; (void)x_captures;
const BV v2029=x_s; (void)v2029;
const BV v2030=b_field(v2029,4); (void)v2030;
const BV v2031=bt("("); (void)v2031;
const BV v2032=bb(b_cmp(v2030,v2031)==0); (void)v2032;
if(v2032.i){
const BV v2033=x_s; (void)v2033;
const BV v2034=bt(")"); (void)v2034;
const BV v2035=bb(1); (void)v2035;
const BV v2036=f_names(v2033, v2034, v2035); (void)v2036;
x_s=v2036;
const BV v2037=x_s; (void)v2037;
const BV v2038=b_field(v2037,12); (void)v2038;
x_captures=v2038;
}
const BV v2039=x_bindings; (void)v2039;
const BV v2040=bt(" "); (void)v2040;
const BV v2041=b_concat(v2039,v2040); (void)v2041;
const BV v2042=x_captures; (void)v2042;
const BV v2043=b_concat(v2041,v2042); (void)v2043;
x_bindings=v2043;
const BV v2044=x_s; (void)v2044;
const BV v2045=bt("=>"); (void)v2045;
const BV v2046=f_need(v2044, v2045); (void)v2046;
x_s=v2046;
const BV v2047=x_isExpr; (void)v2047;
if(v2047.i){
const BV v2048=x_s; (void)v2048;
const BV v2049=b_num("0"); (void)v2049;
const BV v2050=f_expr(v2048, v2049); (void)v2050;
x_s=v2050;
}else{
const BV v2051=x_s; (void)v2051;
const BV v2052=f_parseBlock(v2051); (void)v2052;
x_s=v2052;
}
const BV v2053=x_arms; (void)v2053;
const BV v2054=bt(" ("); (void)v2054;
const BV v2055=b_concat(v2053,v2054); (void)v2055;
const BV v2056=x_owner; (void)v2056;
const BV v2057=b_concat(v2055,v2056); (void)v2057;
const BV v2058=bt(" "); (void)v2058;
const BV v2059=b_concat(v2057,v2058); (void)v2059;
const BV v2060=x_variant; (void)v2060;
const BV v2061=b_concat(v2059,v2060); (void)v2061;
const BV v2062=bt(" "); (void)v2062;
const BV v2063=b_concat(v2061,v2062); (void)v2063;
const BV v2064=x_s; (void)v2064;
const BV v2065=b_field(v2064,12); (void)v2065;
const BV v2066=b_concat(v2063,v2065); (void)v2066;
const BV v2067=bt(")"); (void)v2067;
const BV v2068=b_concat(v2066,v2067); (void)v2068;
x_arms=v2068;
const BV v2069=x_s; (void)v2069;
const BV v2070=f_skipEnds(v2069); (void)v2070;
x_s=v2070;
}
const BV v2071=bt("MatchStmt"); (void)v2071;
BV x_label=v2071; (void)x_label;
const BV v2072=x_isExpr; (void)v2072;
if(v2072.i){
const BV v2073=bt("MatchExpr"); (void)v2073;
x_label=v2073;
}
const BV v2074=x_s; (void)v2074;
const BV v2075=bt("}"); (void)v2075;
const BV v2076=f_need(v2074, v2075); (void)v2076;
const BV v2077=x_label; (void)v2077;
const BV v2078=x_subject; (void)v2078;
const BV v2079=bt(" ("); (void)v2079;
const BV v2080=b_concat(v2078,v2079); (void)v2080;
const BV v2081=x_arms; (void)v2081;
const BV v2082=b_concat(v2080,v2081); (void)v2082;
const BV v2083=bt(") ("); (void)v2083;
const BV v2084=b_concat(v2082,v2083); (void)v2084;
const BV v2085=x_bindings; (void)v2085;
const BV v2086=b_concat(v2084,v2085); (void)v2086;
const BV v2087=bt(")"); (void)v2087;
const BV v2088=b_concat(v2086,v2087); (void)v2088;
const BV v2089=f_makeNode(v2076, v2077, v2088); (void)v2089;
return v2089;
return bi(0);}
BV f_parseSelect(BV x_input){
(void)x_input;
const BV v2090=x_input; (void)v2090;
const BV v2091=bt("{"); (void)v2091;
const BV v2092=f_need(v2090, v2091); (void)v2092;
const BV v2093=f_skipEnds(v2092); (void)v2093;
BV x_s=v2093; (void)x_s;
const BV v2094=bt(""); (void)v2094;
BV x_cases=v2094; (void)x_cases;
const BV v2095=bt("~"); (void)v2095;
BV x_fallback=v2095; (void)x_fallback;
for(;;){
const BV v2096=x_s; (void)v2096;
const BV v2097=b_field(v2096,7); (void)v2097;
const BV v2098=b_num("0"); (void)v2098;
const BV v2099=bb(b_cmp(v2097,v2098)==0); (void)v2099;
BV v2100=v2099;
if(v2099.i){
const BV v2101=x_s; (void)v2101;
const BV v2102=b_field(v2101,4); (void)v2102;
const BV v2103=bt("}"); (void)v2103;
const BV v2104=bb(b_cmp(v2102,v2103)!=0); (void)v2104;
v2100=v2104;}
const BV v2105=v2100; (void)v2105;
if(!v2105.i)break;
const BV v2106=x_s; (void)v2106;
const BV v2107=b_field(v2106,4); (void)v2107;
const BV v2108=bt("case"); (void)v2108;
const BV v2109=bb(b_cmp(v2107,v2108)==0); (void)v2109;
if(v2109.i){
const BV v2110=x_s; (void)v2110;
const BV v2111=f_advance(v2110); (void)v2111;
x_s=v2111;
const BV v2112=bt("~"); (void)v2112;
BV x_binding=v2112; (void)x_binding;
const BV v2113=x_s; (void)v2113;
const BV v2114=b_field(v2113,0); (void)v2114;
const BV v2115=x_s; (void)v2115;
const BV v2116=b_field(v2115,1); (void)v2116;
const BV v2117=x_s; (void)v2117;
const BV v2118=b_field(v2117,2); (void)v2118;
const BV v2119=f_scan(v2114, v2116, v2118); (void)v2119;
BV x_peek=v2119; (void)x_peek;
const BV v2120=x_s; (void)v2120;
const BV v2121=b_field(v2120,3); (void)v2121;
const BV v2122=b_num("1"); (void)v2122;
const BV v2123=bb(b_cmp(v2121,v2122)==0); (void)v2123;
BV v2124=v2123;
if(v2123.i){
const BV v2125=x_peek; (void)v2125;
const BV v2126=b_field(v2125,1); (void)v2126;
const BV v2127=bt("="); (void)v2127;
const BV v2128=bb(b_cmp(v2126,v2127)==0); (void)v2128;
v2124=v2128;}
const BV v2129=v2124; (void)v2129;
if(v2129.i){
const BV v2130=x_s; (void)v2130;
const BV v2131=b_field(v2130,4); (void)v2131;
x_binding=v2131;
const BV v2132=x_s; (void)v2132;
const BV v2133=f_advance(v2132); (void)v2133;
const BV v2134=f_advance(v2133); (void)v2134;
x_s=v2134;
}
const BV v2135=x_s; (void)v2135;
const BV v2136=b_num("0"); (void)v2136;
const BV v2137=f_expr(v2135, v2136); (void)v2137;
x_s=v2137;
const BV v2138=x_s; (void)v2138;
const BV v2139=b_field(v2138,12); (void)v2139;
BV x_operation=v2139; (void)x_operation;
const BV v2140=x_s; (void)v2140;
const BV v2141=bt("=>"); (void)v2141;
const BV v2142=f_need(v2140, v2141); (void)v2142;
const BV v2143=f_parseBlock(v2142); (void)v2143;
x_s=v2143;
const BV v2144=x_cases; (void)v2144;
const BV v2145=bt(" (SelectCase "); (void)v2145;
const BV v2146=b_concat(v2144,v2145); (void)v2146;
const BV v2147=x_binding; (void)v2147;
const BV v2148=b_concat(v2146,v2147); (void)v2148;
const BV v2149=bt(" "); (void)v2149;
const BV v2150=b_concat(v2148,v2149); (void)v2150;
const BV v2151=x_operation; (void)v2151;
const BV v2152=b_concat(v2150,v2151); (void)v2152;
const BV v2153=bt(" "); (void)v2153;
const BV v2154=b_concat(v2152,v2153); (void)v2154;
const BV v2155=x_s; (void)v2155;
const BV v2156=b_field(v2155,12); (void)v2156;
const BV v2157=b_concat(v2154,v2156); (void)v2157;
const BV v2158=bt(")"); (void)v2158;
const BV v2159=b_concat(v2157,v2158); (void)v2159;
x_cases=v2159;
}else{
const BV v2160=x_s; (void)v2160;
const BV v2161=b_field(v2160,4); (void)v2161;
const BV v2162=bt("default"); (void)v2162;
const BV v2163=bb(b_cmp(v2161,v2162)==0); (void)v2163;
BV v2164=v2163;
if(v2163.i){
const BV v2165=x_fallback; (void)v2165;
const BV v2166=bt("~"); (void)v2166;
const BV v2167=bb(b_cmp(v2165,v2166)==0); (void)v2167;
v2164=v2167;}
const BV v2168=v2164; (void)v2168;
if(v2168.i){
const BV v2169=x_s; (void)v2169;
const BV v2170=f_advance(v2169); (void)v2170;
const BV v2171=bt("=>"); (void)v2171;
const BV v2172=f_need(v2170, v2171); (void)v2172;
const BV v2173=f_parseBlock(v2172); (void)v2173;
x_s=v2173;
const BV v2174=x_s; (void)v2174;
const BV v2175=b_field(v2174,12); (void)v2175;
x_fallback=v2175;
}else{
const BV v2176=x_s; (void)v2176;
const BV v2177=f_fail(v2176); (void)v2177;
return v2177;
}
}
const BV v2178=x_s; (void)v2178;
const BV v2179=f_skipEnds(v2178); (void)v2179;
x_s=v2179;
}
const BV v2180=x_cases; (void)v2180;
const BV v2181=bt(""); (void)v2181;
const BV v2182=bb(b_cmp(v2180,v2181)==0); (void)v2182;
BV v2183=v2182;
if(v2182.i){
const BV v2184=x_fallback; (void)v2184;
const BV v2185=bt("~"); (void)v2185;
const BV v2186=bb(b_cmp(v2184,v2185)==0); (void)v2186;
v2183=v2186;}
const BV v2187=v2183; (void)v2187;
if(v2187.i){
const BV v2188=x_s; (void)v2188;
const BV v2189=f_fail(v2188); (void)v2189;
return v2189;
}
const BV v2190=x_s; (void)v2190;
const BV v2191=bt("}"); (void)v2191;
const BV v2192=f_need(v2190, v2191); (void)v2192;
const BV v2193=bt("SelectStmt"); (void)v2193;
const BV v2194=bt("("); (void)v2194;
const BV v2195=x_cases; (void)v2195;
const BV v2196=b_concat(v2194,v2195); (void)v2196;
const BV v2197=bt(") "); (void)v2197;
const BV v2198=b_concat(v2196,v2197); (void)v2198;
const BV v2199=x_fallback; (void)v2199;
const BV v2200=b_concat(v2198,v2199); (void)v2200;
const BV v2201=f_makeNode(v2192, v2193, v2200); (void)v2201;
return v2201;
return bi(0);}
BV f_parseIf(BV x_input, BV x_chain){
(void)x_input;
(void)x_chain;
const BV v2202=x_input; (void)v2202;
const BV v2203=b_num("0"); (void)v2203;
const BV v2204=f_expr(v2202, v2203); (void)v2204;
BV x_s=v2204; (void)x_s;
const BV v2205=x_s; (void)v2205;
const BV v2206=b_field(v2205,12); (void)v2206;
BV x_condition=v2206; (void)x_condition;
const BV v2207=x_s; (void)v2207;
const BV v2208=f_parseBlock(v2207); (void)v2208;
const BV v2209=f_skipEnds(v2208); (void)v2209;
x_s=v2209;
const BV v2210=x_s; (void)v2210;
const BV v2211=b_field(v2210,12); (void)v2211;
BV x_yes=v2211; (void)x_yes;
const BV v2212=bt("~"); (void)v2212;
BV x_no=v2212; (void)x_no;
const BV v2213=x_s; (void)v2213;
const BV v2214=b_field(v2213,4); (void)v2214;
const BV v2215=bt("elif"); (void)v2215;
const BV v2216=bb(b_cmp(v2214,v2215)==0); (void)v2216;
if(v2216.i){
const BV v2217=x_s; (void)v2217;
const BV v2218=f_advance(v2217); (void)v2218;
const BV v2219=bb(1); (void)v2219;
const BV v2220=f_parseIf(v2218, v2219); (void)v2220;
x_s=v2220;
const BV v2221=bt("(Block ("); (void)v2221;
const BV v2222=x_s; (void)v2222;
const BV v2223=b_field(v2222,12); (void)v2223;
const BV v2224=b_concat(v2221,v2223); (void)v2224;
const BV v2225=bt("))"); (void)v2225;
const BV v2226=b_concat(v2224,v2225); (void)v2226;
x_no=v2226;
}else{
const BV v2227=x_s; (void)v2227;
const BV v2228=b_field(v2227,4); (void)v2228;
const BV v2229=bt("else"); (void)v2229;
const BV v2230=bb(b_cmp(v2228,v2229)==0); (void)v2230;
if(v2230.i){
const BV v2231=x_s; (void)v2231;
const BV v2232=f_advance(v2231); (void)v2232;
x_s=v2232;
const BV v2233=x_chain; (void)v2233;
const BV v2234=bb(!v2233.i); (void)v2234;
BV v2235=v2234;
if(v2234.i){
const BV v2236=x_s; (void)v2236;
const BV v2237=b_field(v2236,4); (void)v2237;
const BV v2238=bt("if"); (void)v2238;
const BV v2239=bb(b_cmp(v2237,v2238)==0); (void)v2239;
v2235=v2239;}
const BV v2240=v2235; (void)v2240;
if(v2240.i){
const BV v2241=x_s; (void)v2241;
const BV v2242=f_advance(v2241); (void)v2242;
const BV v2243=bb(0); (void)v2243;
const BV v2244=f_parseIf(v2242, v2243); (void)v2244;
x_s=v2244;
const BV v2245=bt("(Block ("); (void)v2245;
const BV v2246=x_s; (void)v2246;
const BV v2247=b_field(v2246,12); (void)v2247;
const BV v2248=b_concat(v2245,v2247); (void)v2248;
const BV v2249=bt("))"); (void)v2249;
const BV v2250=b_concat(v2248,v2249); (void)v2250;
x_no=v2250;
}else{
const BV v2251=x_s; (void)v2251;
const BV v2252=f_parseBlock(v2251); (void)v2252;
x_s=v2252;
const BV v2253=x_s; (void)v2253;
const BV v2254=b_field(v2253,12); (void)v2254;
x_no=v2254;
}
}
}
const BV v2255=x_s; (void)v2255;
const BV v2256=bt("IfStmt"); (void)v2256;
const BV v2257=x_condition; (void)v2257;
const BV v2258=bt(" "); (void)v2258;
const BV v2259=b_concat(v2257,v2258); (void)v2259;
const BV v2260=x_yes; (void)v2260;
const BV v2261=b_concat(v2259,v2260); (void)v2261;
const BV v2262=bt(" "); (void)v2262;
const BV v2263=b_concat(v2261,v2262); (void)v2263;
const BV v2264=x_no; (void)v2264;
const BV v2265=b_concat(v2263,v2264); (void)v2265;
const BV v2266=f_makeNode(v2255, v2256, v2265); (void)v2266;
return v2266;
return bi(0);}
BV f_assignment(BV x_input){
(void)x_input;
const BV v2267=x_input; (void)v2267;
const BV v2268=b_field(v2267,3); (void)v2268;
const BV v2269=b_num("1"); (void)v2269;
const BV v2270=bb(b_cmp(v2268,v2269)==0); (void)v2270;
if(v2270.i){
const BV v2271=x_input; (void)v2271;
const BV v2272=b_field(v2271,0); (void)v2272;
const BV v2273=x_input; (void)v2273;
const BV v2274=b_field(v2273,1); (void)v2274;
const BV v2275=x_input; (void)v2275;
const BV v2276=b_field(v2275,2); (void)v2276;
const BV v2277=f_scan(v2272, v2274, v2276); (void)v2277;
BV x_peek=v2277; (void)x_peek;
const BV v2278=x_peek; (void)v2278;
const BV v2279=b_field(v2278,1); (void)v2279;
BV x_op=v2279; (void)x_op;
const BV v2280=x_op; (void)v2280;
const BV v2281=bt("="); (void)v2281;
const BV v2282=bb(b_cmp(v2280,v2281)==0); (void)v2282;
BV v2283=v2282;
if(!v2282.i){
const BV v2284=x_op; (void)v2284;
const BV v2285=bt("+="); (void)v2285;
const BV v2286=bb(b_cmp(v2284,v2285)==0); (void)v2286;
v2283=v2286;}
const BV v2287=v2283; (void)v2287;
BV v2288=v2287;
if(!v2287.i){
const BV v2289=x_op; (void)v2289;
const BV v2290=bt("-="); (void)v2290;
const BV v2291=bb(b_cmp(v2289,v2290)==0); (void)v2291;
v2288=v2291;}
const BV v2292=v2288; (void)v2292;
BV v2293=v2292;
if(!v2292.i){
const BV v2294=x_op; (void)v2294;
const BV v2295=bt("*="); (void)v2295;
const BV v2296=bb(b_cmp(v2294,v2295)==0); (void)v2296;
v2293=v2296;}
const BV v2297=v2293; (void)v2297;
BV v2298=v2297;
if(!v2297.i){
const BV v2299=x_op; (void)v2299;
const BV v2300=bt("/="); (void)v2300;
const BV v2301=bb(b_cmp(v2299,v2300)==0); (void)v2301;
v2298=v2301;}
const BV v2302=v2298; (void)v2302;
BV v2303=v2302;
if(!v2302.i){
const BV v2304=x_op; (void)v2304;
const BV v2305=bt("%="); (void)v2305;
const BV v2306=bb(b_cmp(v2304,v2305)==0); (void)v2306;
v2303=v2306;}
const BV v2307=v2303; (void)v2307;
if(v2307.i){
const BV v2308=x_input; (void)v2308;
const BV v2309=f_advance(v2308); (void)v2309;
const BV v2310=f_advance(v2309); (void)v2310;
const BV v2311=b_num("0"); (void)v2311;
const BV v2312=f_expr(v2310, v2311); (void)v2312;
BV x_rhs=v2312; (void)x_rhs;
const BV v2313=x_rhs; (void)v2313;
const BV v2314=b_field(v2313,12); (void)v2314;
BV x_value=v2314; (void)x_value;
const BV v2315=x_op; (void)v2315;
const BV v2316=bt("="); (void)v2316;
const BV v2317=bb(b_cmp(v2315,v2316)!=0); (void)v2317;
if(v2317.i){
const BV v2318=bt("(BinaryExpr (NameExpr "); (void)v2318;
const BV v2319=x_input; (void)v2319;
const BV v2320=b_field(v2319,4); (void)v2320;
const BV v2321=b_concat(v2318,v2320); (void)v2321;
const BV v2322=bt(") "); (void)v2322;
const BV v2323=b_concat(v2321,v2322); (void)v2323;
const BV v2324=x_op; (void)v2324;
const BV v2325=b_num("0"); (void)v2325;
const BV v2326=b_num("1"); (void)v2326;
const BV v2327=b_text_slice(v2324, v2325, v2326); (void)v2327;
const BV v2328=b_concat(v2323,v2327); (void)v2328;
const BV v2329=bt(" "); (void)v2329;
const BV v2330=b_concat(v2328,v2329); (void)v2330;
const BV v2331=x_value; (void)v2331;
const BV v2332=b_concat(v2330,v2331); (void)v2332;
const BV v2333=bt(")"); (void)v2333;
const BV v2334=b_concat(v2332,v2333); (void)v2334;
x_value=v2334;
}
const BV v2335=x_rhs; (void)v2335;
const BV v2336=bt("AssignStmt"); (void)v2336;
const BV v2337=x_input; (void)v2337;
const BV v2338=b_field(v2337,4); (void)v2338;
const BV v2339=bt(" "); (void)v2339;
const BV v2340=b_concat(v2338,v2339); (void)v2340;
const BV v2341=x_value; (void)v2341;
const BV v2342=b_concat(v2340,v2341); (void)v2342;
const BV v2343=f_makeNode(v2335, v2336, v2342); (void)v2343;
return v2343;
}
}
const BV v2344=x_input; (void)v2344;
const BV v2345=b_num("0"); (void)v2345;
const BV v2346=f_expr(v2344, v2345); (void)v2346;
BV x_s=v2346; (void)x_s;
const BV v2347=x_s; (void)v2347;
const BV v2348=b_field(v2347,4); (void)v2348;
const BV v2349=bt("="); (void)v2349;
const BV v2350=bb(b_cmp(v2348,v2349)!=0); (void)v2350;
if(v2350.i){
const BV v2351=x_s; (void)v2351;
const BV v2352=bt("ExprStmt"); (void)v2352;
const BV v2353=x_s; (void)v2353;
const BV v2354=b_field(v2353,12); (void)v2354;
const BV v2355=f_makeNode(v2351, v2352, v2354); (void)v2355;
return v2355;
}
const BV v2356=x_s; (void)v2356;
const BV v2357=b_field(v2356,13); (void)v2357;
BV x_label=v2357; (void)x_label;
const BV v2358=x_s; (void)v2358;
const BV v2359=b_field(v2358,12); (void)v2359;
BV x_lhs=v2359; (void)x_lhs;
const BV v2360=x_label; (void)v2360;
const BV v2361=bt("DerefExpr"); (void)v2361;
const BV v2362=bb(b_cmp(v2360,v2361)==0); (void)v2362;
if(v2362.i){
const BV v2363=x_s; (void)v2363;
const BV v2364=b_field(v2363,14); (void)v2364;
x_lhs=v2364;
}else{
const BV v2365=x_label; (void)v2365;
const BV v2366=bt("FieldExpr"); (void)v2366;
const BV v2367=bb(b_cmp(v2365,v2366)!=0); (void)v2367;
BV v2368=v2367;
if(v2367.i){
const BV v2369=x_label; (void)v2369;
const BV v2370=bt("IndexExpr"); (void)v2370;
const BV v2371=bb(b_cmp(v2369,v2370)!=0); (void)v2371;
v2368=v2371;}
const BV v2372=v2368; (void)v2372;
if(v2372.i){
const BV v2373=x_s; (void)v2373;
const BV v2374=f_fail(v2373); (void)v2374;
return v2374;
}
}
const BV v2375=x_s; (void)v2375;
const BV v2376=f_advance(v2375); (void)v2376;
const BV v2377=b_num("0"); (void)v2377;
const BV v2378=f_expr(v2376, v2377); (void)v2378;
x_s=v2378;
const BV v2379=x_lhs; (void)v2379;
const BV v2380=bt(" "); (void)v2380;
const BV v2381=b_concat(v2379,v2380); (void)v2381;
const BV v2382=x_s; (void)v2382;
const BV v2383=b_field(v2382,12); (void)v2383;
const BV v2384=b_concat(v2381,v2383); (void)v2384;
BV x_body=v2384; (void)x_body;
const BV v2385=x_label; (void)v2385;
const BV v2386=bt("DerefExpr"); (void)v2386;
const BV v2387=bb(b_cmp(v2385,v2386)==0); (void)v2387;
if(v2387.i){
const BV v2388=x_s; (void)v2388;
const BV v2389=bt("DerefAssignStmt"); (void)v2389;
const BV v2390=x_body; (void)v2390;
const BV v2391=f_makeNode(v2388, v2389, v2390); (void)v2391;
return v2391;
}
const BV v2392=x_label; (void)v2392;
const BV v2393=bt("IndexExpr"); (void)v2393;
const BV v2394=bb(b_cmp(v2392,v2393)==0); (void)v2394;
if(v2394.i){
const BV v2395=x_s; (void)v2395;
const BV v2396=bt("IndexAssignStmt"); (void)v2396;
const BV v2397=x_body; (void)v2397;
const BV v2398=f_makeNode(v2395, v2396, v2397); (void)v2398;
return v2398;
}
const BV v2399=x_s; (void)v2399;
const BV v2400=bt("FieldAssignStmt"); (void)v2400;
const BV v2401=x_body; (void)v2401;
const BV v2402=f_makeNode(v2399, v2400, v2401); (void)v2402;
return v2402;
return bi(0);}
BV f_statement(BV x_input){
(void)x_input;
const BV v2403=x_input; (void)v2403;
const BV v2404=b_field(v2403,4); (void)v2404;
BV x_w=v2404; (void)x_w;
const BV v2405=x_input; (void)v2405;
const BV v2406=f_advance(v2405); (void)v2406;
BV x_s=v2406; (void)x_s;
const BV v2407=x_w; (void)v2407;
const BV v2408=bt("let"); (void)v2408;
const BV v2409=bb(b_cmp(v2407,v2408)==0); (void)v2409;
BV v2410=v2409;
if(!v2409.i){
const BV v2411=x_w; (void)v2411;
const BV v2412=bt("const"); (void)v2412;
const BV v2413=bb(b_cmp(v2411,v2412)==0); (void)v2413;
v2410=v2413;}
const BV v2414=v2410; (void)v2414;
BV v2415=v2414;
if(!v2414.i){
const BV v2416=x_w; (void)v2416;
const BV v2417=bt("var"); (void)v2417;
const BV v2418=bb(b_cmp(v2416,v2417)==0); (void)v2418;
v2415=v2418;}
const BV v2419=v2415; (void)v2419;
if(v2419.i){
const BV v2420=x_s; (void)v2420;
const BV v2421=b_field(v2420,4); (void)v2421;
BV x_title=v2421; (void)x_title;
const BV v2422=x_s; (void)v2422;
const BV v2423=f_nameToken(v2422); (void)v2423;
x_s=v2423;
const BV v2424=bt("~"); (void)v2424;
BV x_ty=v2424; (void)x_ty;
const BV v2425=x_s; (void)v2425;
const BV v2426=b_field(v2425,4); (void)v2426;
const BV v2427=bt(":"); (void)v2427;
const BV v2428=bb(b_cmp(v2426,v2427)==0); (void)v2428;
if(v2428.i){
const BV v2429=x_s; (void)v2429;
const BV v2430=f_advance(v2429); (void)v2430;
const BV v2431=f_typeNode(v2430); (void)v2431;
x_s=v2431;
const BV v2432=x_s; (void)v2432;
const BV v2433=b_field(v2432,12); (void)v2433;
x_ty=v2433;
}
const BV v2434=x_s; (void)v2434;
const BV v2435=bt("="); (void)v2435;
const BV v2436=f_need(v2434, v2435); (void)v2436;
const BV v2437=b_num("0"); (void)v2437;
const BV v2438=f_expr(v2436, v2437); (void)v2438;
x_s=v2438;
const BV v2439=x_s; (void)v2439;
const BV v2440=bt("LetStmt"); (void)v2440;
const BV v2441=x_title; (void)v2441;
const BV v2442=bt(" "); (void)v2442;
const BV v2443=b_concat(v2441,v2442); (void)v2443;
const BV v2444=x_ty; (void)v2444;
const BV v2445=b_concat(v2443,v2444); (void)v2445;
const BV v2446=bt(" "); (void)v2446;
const BV v2447=b_concat(v2445,v2446); (void)v2447;
const BV v2448=x_s; (void)v2448;
const BV v2449=b_field(v2448,12); (void)v2449;
const BV v2450=b_concat(v2447,v2449); (void)v2450;
const BV v2451=bt(" "); (void)v2451;
const BV v2452=b_concat(v2450,v2451); (void)v2452;
const BV v2453=x_w; (void)v2453;
const BV v2454=bt("var"); (void)v2454;
const BV v2455=bb(b_cmp(v2453,v2454)==0); (void)v2455;
const BV v2456=f_truth(v2455); (void)v2456;
const BV v2457=b_concat(v2452,v2456); (void)v2457;
const BV v2458=f_makeNode(v2439, v2440, v2457); (void)v2458;
return v2458;
}
const BV v2459=x_w; (void)v2459;
const BV v2460=bt("return"); (void)v2460;
const BV v2461=bb(b_cmp(v2459,v2460)==0); (void)v2461;
if(v2461.i){
const BV v2462=x_s; (void)v2462;
const BV v2463=b_field(v2462,3); (void)v2463;
const BV v2464=b_num("6"); (void)v2464;
const BV v2465=bb(b_cmp(v2463,v2464)==0); (void)v2465;
BV v2466=v2465;
if(!v2465.i){
const BV v2467=x_s; (void)v2467;
const BV v2468=b_field(v2467,4); (void)v2468;
const BV v2469=bt(";"); (void)v2469;
const BV v2470=bb(b_cmp(v2468,v2469)==0); (void)v2470;
v2466=v2470;}
const BV v2471=v2466; (void)v2471;
BV v2472=v2471;
if(!v2471.i){
const BV v2473=x_s; (void)v2473;
const BV v2474=b_field(v2473,4); (void)v2474;
const BV v2475=bt("}"); (void)v2475;
const BV v2476=bb(b_cmp(v2474,v2475)==0); (void)v2476;
v2472=v2476;}
const BV v2477=v2472; (void)v2477;
if(v2477.i){
const BV v2478=x_s; (void)v2478;
const BV v2479=bt("ReturnStmt"); (void)v2479;
const BV v2480=bt("~"); (void)v2480;
const BV v2481=f_makeNode(v2478, v2479, v2480); (void)v2481;
return v2481;
}
const BV v2482=x_s; (void)v2482;
const BV v2483=b_num("0"); (void)v2483;
const BV v2484=f_expr(v2482, v2483); (void)v2484;
x_s=v2484;
const BV v2485=x_s; (void)v2485;
const BV v2486=bt("ReturnStmt"); (void)v2486;
const BV v2487=x_s; (void)v2487;
const BV v2488=b_field(v2487,12); (void)v2488;
const BV v2489=f_makeNode(v2485, v2486, v2488); (void)v2489;
return v2489;
}
const BV v2490=x_w; (void)v2490;
const BV v2491=bt("parallel"); (void)v2491;
const BV v2492=bb(b_cmp(v2490,v2491)==0); (void)v2492;
if(v2492.i){
const BV v2493=bt("~"); (void)v2493;
BV x_workers=v2493; (void)x_workers;
const BV v2494=x_s; (void)v2494;
BV x_start=v2494; (void)x_start;
const BV v2495=x_s; (void)v2495;
const BV v2496=b_field(v2495,4); (void)v2496;
const BV v2497=bt("("); (void)v2497;
const BV v2498=bb(b_cmp(v2496,v2497)==0); (void)v2498;
if(v2498.i){
const BV v2499=x_s; (void)v2499;
const BV v2500=f_advance(v2499); (void)v2500;
BV x_count=v2500; (void)x_count;
const BV v2501=x_count; (void)v2501;
const BV v2502=b_field(v2501,3); (void)v2502;
const BV v2503=b_num("2"); (void)v2503;
const BV v2504=bb(b_cmp(v2502,v2503)==0); (void)v2504;
if(v2504.i){
const BV v2505=x_count; (void)v2505;
const BV v2506=f_advance(v2505); (void)v2506;
BV x_closeToken=v2506; (void)x_closeToken;
const BV v2507=x_closeToken; (void)v2507;
const BV v2508=b_field(v2507,4); (void)v2508;
const BV v2509=bt(")"); (void)v2509;
const BV v2510=bb(b_cmp(v2508,v2509)==0); (void)v2510;
if(v2510.i){
const BV v2511=x_count; (void)v2511;
const BV v2512=b_field(v2511,4); (void)v2512;
x_workers=v2512;
const BV v2513=x_closeToken; (void)v2513;
const BV v2514=f_advance(v2513); (void)v2514;
x_start=v2514;
}
}
}
const BV v2515=x_start; (void)v2515;
const BV v2516=b_field(v2515,4); (void)v2516;
const BV v2517=bt("for"); (void)v2517;
const BV v2518=bb(b_cmp(v2516,v2517)==0); (void)v2518;
if(v2518.i){
const BV v2519=x_start; (void)v2519;
const BV v2520=f_statement(v2519); (void)v2520;
x_s=v2520;
const BV v2521=x_s; (void)v2521;
const BV v2522=bt("ParallelForStmt"); (void)v2522;
const BV v2523=x_workers; (void)v2523;
const BV v2524=bt(" "); (void)v2524;
const BV v2525=b_concat(v2523,v2524); (void)v2525;
const BV v2526=x_s; (void)v2526;
const BV v2527=b_field(v2526,12); (void)v2527;
const BV v2528=b_concat(v2525,v2527); (void)v2528;
const BV v2529=f_makeNode(v2521, v2522, v2528); (void)v2529;
return v2529;
}
}
const BV v2530=x_w; (void)v2530;
const BV v2531=bt("if"); (void)v2531;
const BV v2532=bb(b_cmp(v2530,v2531)==0); (void)v2532;
if(v2532.i){
const BV v2533=x_s; (void)v2533;
const BV v2534=bb(0); (void)v2534;
const BV v2535=f_parseIf(v2533, v2534); (void)v2535;
return v2535;
}
const BV v2536=x_w; (void)v2536;
const BV v2537=bt("match"); (void)v2537;
const BV v2538=bb(b_cmp(v2536,v2537)==0); (void)v2538;
if(v2538.i){
const BV v2539=x_s; (void)v2539;
const BV v2540=bb(0); (void)v2540;
const BV v2541=f_patterns(v2539, v2540); (void)v2541;
return v2541;
}
const BV v2542=x_w; (void)v2542;
const BV v2543=bt("select"); (void)v2543;
const BV v2544=bb(b_cmp(v2542,v2543)==0); (void)v2544;
if(v2544.i){
const BV v2545=x_s; (void)v2545;
const BV v2546=f_parseSelect(v2545); (void)v2546;
return v2546;
}
const BV v2547=x_w; (void)v2547;
const BV v2548=bt("break"); (void)v2548;
const BV v2549=bb(b_cmp(v2547,v2548)==0); (void)v2549;
if(v2549.i){
const BV v2550=x_s; (void)v2550;
const BV v2551=bt("BreakStmt"); (void)v2551;
const BV v2552=bt(""); (void)v2552;
const BV v2553=f_makeNode(v2550, v2551, v2552); (void)v2553;
return v2553;
}
const BV v2554=x_w; (void)v2554;
const BV v2555=bt("continue"); (void)v2555;
const BV v2556=bb(b_cmp(v2554,v2555)==0); (void)v2556;
if(v2556.i){
const BV v2557=x_s; (void)v2557;
const BV v2558=bt("ContinueStmt"); (void)v2558;
const BV v2559=bt(""); (void)v2559;
const BV v2560=f_makeNode(v2557, v2558, v2559); (void)v2560;
return v2560;
}
const BV v2561=x_w; (void)v2561;
const BV v2562=bt("defer"); (void)v2562;
const BV v2563=bb(b_cmp(v2561,v2562)==0); (void)v2563;
BV v2564=v2563;
if(!v2563.i){
const BV v2565=x_w; (void)v2565;
const BV v2566=bt("spawn"); (void)v2566;
const BV v2567=bb(b_cmp(v2565,v2566)==0); (void)v2567;
v2564=v2567;}
const BV v2568=v2564; (void)v2568;
if(v2568.i){
const BV v2569=x_s; (void)v2569;
const BV v2570=f_parseBlock(v2569); (void)v2570;
x_s=v2570;
const BV v2571=x_w; (void)v2571;
const BV v2572=bt("defer"); (void)v2572;
const BV v2573=bb(b_cmp(v2571,v2572)==0); (void)v2573;
if(v2573.i){
const BV v2574=x_s; (void)v2574;
const BV v2575=bt("DeferStmt"); (void)v2575;
const BV v2576=x_s; (void)v2576;
const BV v2577=b_field(v2576,12); (void)v2577;
const BV v2578=f_makeNode(v2574, v2575, v2577); (void)v2578;
return v2578;
}
const BV v2579=x_s; (void)v2579;
const BV v2580=bt("SpawnStmt"); (void)v2580;
const BV v2581=x_s; (void)v2581;
const BV v2582=b_field(v2581,12); (void)v2582;
const BV v2583=f_makeNode(v2579, v2580, v2582); (void)v2583;
return v2583;
}
const BV v2584=x_w; (void)v2584;
const BV v2585=bt("try"); (void)v2585;
const BV v2586=bb(b_cmp(v2584,v2585)==0); (void)v2586;
if(v2586.i){
const BV v2587=x_s; (void)v2587;
const BV v2588=f_parseBlock(v2587); (void)v2588;
const BV v2589=f_skipEnds(v2588); (void)v2589;
const BV v2590=bt("catch"); (void)v2590;
const BV v2591=f_need(v2589, v2590); (void)v2591;
x_s=v2591;
const BV v2592=x_s; (void)v2592;
const BV v2593=b_field(v2592,12); (void)v2593;
BV x_body=v2593; (void)x_body;
const BV v2594=x_s; (void)v2594;
const BV v2595=b_field(v2594,4); (void)v2595;
BV x_errorName=v2595; (void)x_errorName;
const BV v2596=x_s; (void)v2596;
const BV v2597=f_nameToken(v2596); (void)v2597;
const BV v2598=f_parseBlock(v2597); (void)v2598;
x_s=v2598;
const BV v2599=x_s; (void)v2599;
const BV v2600=bt("TryCatchStmt"); (void)v2600;
const BV v2601=x_body; (void)v2601;
const BV v2602=bt(" "); (void)v2602;
const BV v2603=b_concat(v2601,v2602); (void)v2603;
const BV v2604=x_errorName; (void)v2604;
const BV v2605=b_concat(v2603,v2604); (void)v2605;
const BV v2606=bt(" "); (void)v2606;
const BV v2607=b_concat(v2605,v2606); (void)v2607;
const BV v2608=x_s; (void)v2608;
const BV v2609=b_field(v2608,12); (void)v2609;
const BV v2610=b_concat(v2607,v2609); (void)v2610;
const BV v2611=f_makeNode(v2599, v2600, v2610); (void)v2611;
return v2611;
}
const BV v2612=x_w; (void)v2612;
const BV v2613=bt("do"); (void)v2613;
const BV v2614=bb(b_cmp(v2612,v2613)==0); (void)v2614;
if(v2614.i){
const BV v2615=x_s; (void)v2615;
const BV v2616=f_parseBlock(v2615); (void)v2616;
const BV v2617=f_skipEnds(v2616); (void)v2617;
x_s=v2617;
const BV v2618=x_s; (void)v2618;
const BV v2619=b_field(v2618,12); (void)v2619;
BV x_body=v2619; (void)x_body;
const BV v2620=x_s; (void)v2620;
const BV v2621=bt("while"); (void)v2621;
const BV v2622=f_need(v2620, v2621); (void)v2622;
const BV v2623=b_num("0"); (void)v2623;
const BV v2624=f_expr(v2622, v2623); (void)v2624;
x_s=v2624;
const BV v2625=x_s; (void)v2625;
const BV v2626=bt("DoWhileStmt"); (void)v2626;
const BV v2627=x_body; (void)v2627;
const BV v2628=bt(" "); (void)v2628;
const BV v2629=b_concat(v2627,v2628); (void)v2629;
const BV v2630=x_s; (void)v2630;
const BV v2631=b_field(v2630,12); (void)v2631;
const BV v2632=b_concat(v2629,v2631); (void)v2632;
const BV v2633=f_makeNode(v2625, v2626, v2632); (void)v2633;
return v2633;
}
const BV v2634=x_w; (void)v2634;
const BV v2635=bt("for"); (void)v2635;
const BV v2636=bb(b_cmp(v2634,v2635)==0); (void)v2636;
BV v2637=v2636;
if(!v2636.i){
const BV v2638=x_w; (void)v2638;
const BV v2639=bt("while"); (void)v2639;
const BV v2640=bb(b_cmp(v2638,v2639)==0); (void)v2640;
v2637=v2640;}
const BV v2641=v2637; (void)v2641;
if(v2641.i){
const BV v2642=x_s; (void)v2642;
const BV v2643=b_field(v2642,4); (void)v2643;
BV x_title=v2643; (void)x_title;
const BV v2644=x_w; (void)v2644;
const BV v2645=bt("for"); (void)v2645;
const BV v2646=bb(b_cmp(v2644,v2645)==0); (void)v2646;
if(v2646.i){
const BV v2647=x_s; (void)v2647;
const BV v2648=f_nameToken(v2647); (void)v2648;
const BV v2649=bt("in"); (void)v2649;
const BV v2650=f_need(v2648, v2649); (void)v2650;
x_s=v2650;
}
const BV v2651=x_s; (void)v2651;
const BV v2652=b_num("0"); (void)v2652;
const BV v2653=f_expr(v2651, v2652); (void)v2653;
x_s=v2653;
const BV v2654=x_s; (void)v2654;
const BV v2655=b_field(v2654,12); (void)v2655;
BV x_condition=v2655; (void)x_condition;
const BV v2656=x_s; (void)v2656;
const BV v2657=f_parseBlock(v2656); (void)v2657;
x_s=v2657;
const BV v2658=x_w; (void)v2658;
const BV v2659=bt("for"); (void)v2659;
const BV v2660=bb(b_cmp(v2658,v2659)==0); (void)v2660;
if(v2660.i){
const BV v2661=x_s; (void)v2661;
const BV v2662=bt("ForStmt"); (void)v2662;
const BV v2663=x_title; (void)v2663;
const BV v2664=bt(" "); (void)v2664;
const BV v2665=b_concat(v2663,v2664); (void)v2665;
const BV v2666=x_condition; (void)v2666;
const BV v2667=b_concat(v2665,v2666); (void)v2667;
const BV v2668=bt(" "); (void)v2668;
const BV v2669=b_concat(v2667,v2668); (void)v2669;
const BV v2670=x_s; (void)v2670;
const BV v2671=b_field(v2670,12); (void)v2671;
const BV v2672=b_concat(v2669,v2671); (void)v2672;
const BV v2673=f_makeNode(v2661, v2662, v2672); (void)v2673;
return v2673;
}
const BV v2674=x_s; (void)v2674;
const BV v2675=bt("WhileStmt"); (void)v2675;
const BV v2676=x_condition; (void)v2676;
const BV v2677=bt(" "); (void)v2677;
const BV v2678=b_concat(v2676,v2677); (void)v2678;
const BV v2679=x_s; (void)v2679;
const BV v2680=b_field(v2679,12); (void)v2680;
const BV v2681=b_concat(v2678,v2680); (void)v2681;
const BV v2682=f_makeNode(v2674, v2675, v2681); (void)v2682;
return v2682;
}
const BV v2683=x_input; (void)v2683;
const BV v2684=f_assignment(v2683); (void)v2684;
return v2684;
return bi(0);}
BV f_parseBlock(BV x_input){
(void)x_input;
const BV v2685=x_input; (void)v2685;
const BV v2686=bt("{"); (void)v2686;
const BV v2687=f_need(v2685, v2686); (void)v2687;
const BV v2688=f_skipEnds(v2687); (void)v2688;
BV x_s=v2688; (void)x_s;
const BV v2689=bt(""); (void)v2689;
BV x_body=v2689; (void)x_body;
for(;;){
const BV v2690=x_s; (void)v2690;
const BV v2691=b_field(v2690,3); (void)v2691;
const BV v2692=b_num("0"); (void)v2692;
const BV v2693=bb(b_cmp(v2691,v2692)>0); (void)v2693;
BV v2694=v2693;
if(v2693.i){
const BV v2695=x_s; (void)v2695;
const BV v2696=b_field(v2695,7); (void)v2696;
const BV v2697=b_num("0"); (void)v2697;
const BV v2698=bb(b_cmp(v2696,v2697)==0); (void)v2698;
v2694=v2698;}
const BV v2699=v2694; (void)v2699;
BV v2700=v2699;
if(v2699.i){
const BV v2701=x_s; (void)v2701;
const BV v2702=b_field(v2701,4); (void)v2702;
const BV v2703=bt("}"); (void)v2703;
const BV v2704=bb(b_cmp(v2702,v2703)!=0); (void)v2704;
v2700=v2704;}
const BV v2705=v2700; (void)v2705;
if(!v2705.i)break;
const BV v2706=x_s; (void)v2706;
const BV v2707=f_statement(v2706); (void)v2707;
const BV v2708=f_skipEnds(v2707); (void)v2708;
x_s=v2708;
const BV v2709=x_body; (void)v2709;
const BV v2710=bt(" "); (void)v2710;
const BV v2711=b_concat(v2709,v2710); (void)v2711;
const BV v2712=x_s; (void)v2712;
const BV v2713=b_field(v2712,12); (void)v2713;
const BV v2714=b_concat(v2711,v2713); (void)v2714;
x_body=v2714;
}
const BV v2715=x_s; (void)v2715;
const BV v2716=bt("}"); (void)v2716;
const BV v2717=f_need(v2715, v2716); (void)v2717;
const BV v2718=bt("Block"); (void)v2718;
const BV v2719=bt("("); (void)v2719;
const BV v2720=x_body; (void)v2720;
const BV v2721=b_concat(v2719,v2720); (void)v2721;
const BV v2722=bt(")"); (void)v2722;
const BV v2723=b_concat(v2721,v2722); (void)v2723;
const BV v2724=f_makeNode(v2717, v2718, v2723); (void)v2724;
return v2724;
return bi(0);}
BV f_declarationType(BV x_input, BV x_isRecord){
(void)x_input;
(void)x_isRecord;
const BV v2725=x_input; (void)v2725;
const BV v2726=b_field(v2725,4); (void)v2726;
BV x_title=v2726; (void)x_title;
const BV v2727=x_input; (void)v2727;
const BV v2728=f_nameToken(v2727); (void)v2728;
BV x_s=v2728; (void)x_s;
const BV v2729=bt("()"); (void)v2729;
BV x_generics=v2729; (void)x_generics;
const BV v2730=x_s; (void)v2730;
const BV v2731=b_field(v2730,4); (void)v2731;
const BV v2732=bt("<"); (void)v2732;
const BV v2733=bb(b_cmp(v2731,v2732)==0); (void)v2733;
if(v2733.i){
const BV v2734=x_s; (void)v2734;
const BV v2735=bt(">"); (void)v2735;
const BV v2736=bb(0); (void)v2736;
const BV v2737=f_names(v2734, v2735, v2736); (void)v2737;
x_s=v2737;
const BV v2738=x_s; (void)v2738;
const BV v2739=b_field(v2738,12); (void)v2739;
x_generics=v2739;
}
const BV v2740=x_s; (void)v2740;
const BV v2741=bt("{"); (void)v2741;
const BV v2742=f_need(v2740, v2741); (void)v2742;
const BV v2743=f_skipEnds(v2742); (void)v2743;
x_s=v2743;
const BV v2744=bt(""); (void)v2744;
BV x_body=v2744; (void)x_body;
for(;;){
const BV v2745=x_s; (void)v2745;
const BV v2746=b_field(v2745,7); (void)v2746;
const BV v2747=b_num("0"); (void)v2747;
const BV v2748=bb(b_cmp(v2746,v2747)==0); (void)v2748;
BV v2749=v2748;
if(v2748.i){
const BV v2750=x_s; (void)v2750;
const BV v2751=b_field(v2750,4); (void)v2751;
const BV v2752=bt("}"); (void)v2752;
const BV v2753=bb(b_cmp(v2751,v2752)!=0); (void)v2753;
v2749=v2753;}
const BV v2754=v2749; (void)v2754;
if(!v2754.i)break;
const BV v2755=x_s; (void)v2755;
const BV v2756=b_field(v2755,4); (void)v2756;
BV x_member=v2756; (void)x_member;
const BV v2757=x_s; (void)v2757;
const BV v2758=f_nameToken(v2757); (void)v2758;
x_s=v2758;
const BV v2759=x_isRecord; (void)v2759;
if(v2759.i){
const BV v2760=x_s; (void)v2760;
const BV v2761=bt(":"); (void)v2761;
const BV v2762=f_need(v2760, v2761); (void)v2762;
const BV v2763=f_typeNode(v2762); (void)v2763;
x_s=v2763;
const BV v2764=x_body; (void)v2764;
const BV v2765=bt(" (RecordField "); (void)v2765;
const BV v2766=b_concat(v2764,v2765); (void)v2766;
const BV v2767=x_member; (void)v2767;
const BV v2768=b_concat(v2766,v2767); (void)v2768;
const BV v2769=bt(" "); (void)v2769;
const BV v2770=b_concat(v2768,v2769); (void)v2770;
const BV v2771=x_s; (void)v2771;
const BV v2772=b_field(v2771,12); (void)v2772;
const BV v2773=b_concat(v2770,v2772); (void)v2773;
const BV v2774=bt(")"); (void)v2774;
const BV v2775=b_concat(v2773,v2774); (void)v2775;
x_body=v2775;
}else{
const BV v2776=bt(""); (void)v2776;
BV x_values=v2776; (void)x_values;
const BV v2777=x_s; (void)v2777;
const BV v2778=b_field(v2777,4); (void)v2778;
const BV v2779=bt("("); (void)v2779;
const BV v2780=bb(b_cmp(v2778,v2779)==0); (void)v2780;
if(v2780.i){
const BV v2781=x_s; (void)v2781;
const BV v2782=f_advance(v2781); (void)v2782;
x_s=v2782;
const BV v2783=x_s; (void)v2783;
const BV v2784=b_field(v2783,4); (void)v2784;
const BV v2785=bt(")"); (void)v2785;
const BV v2786=bb(b_cmp(v2784,v2785)!=0); (void)v2786;
if(v2786.i){
for(;;){
const BV v2787=x_s; (void)v2787;
const BV v2788=b_field(v2787,7); (void)v2788;
const BV v2789=b_num("0"); (void)v2789;
const BV v2790=bb(b_cmp(v2788,v2789)==0); (void)v2790;
if(!v2790.i)break;
const BV v2791=x_s; (void)v2791;
const BV v2792=f_typeNode(v2791); (void)v2792;
x_s=v2792;
const BV v2793=x_values; (void)v2793;
const BV v2794=bt(" "); (void)v2794;
const BV v2795=b_concat(v2793,v2794); (void)v2795;
const BV v2796=x_s; (void)v2796;
const BV v2797=b_field(v2796,12); (void)v2797;
const BV v2798=b_concat(v2795,v2797); (void)v2798;
x_values=v2798;
const BV v2799=x_s; (void)v2799;
const BV v2800=b_field(v2799,4); (void)v2800;
const BV v2801=bt(","); (void)v2801;
const BV v2802=bb(b_cmp(v2800,v2801)!=0); (void)v2802;
if(v2802.i){
break;
}
const BV v2803=x_s; (void)v2803;
const BV v2804=f_advance(v2803); (void)v2804;
x_s=v2804;
}
}
const BV v2805=x_s; (void)v2805;
const BV v2806=bt(")"); (void)v2806;
const BV v2807=f_need(v2805, v2806); (void)v2807;
x_s=v2807;
}
const BV v2808=x_body; (void)v2808;
const BV v2809=bt(" (EnumVariant "); (void)v2809;
const BV v2810=b_concat(v2808,v2809); (void)v2810;
const BV v2811=x_member; (void)v2811;
const BV v2812=b_concat(v2810,v2811); (void)v2812;
const BV v2813=bt(" ("); (void)v2813;
const BV v2814=b_concat(v2812,v2813); (void)v2814;
const BV v2815=x_values; (void)v2815;
const BV v2816=b_concat(v2814,v2815); (void)v2816;
const BV v2817=bt("))"); (void)v2817;
const BV v2818=b_concat(v2816,v2817); (void)v2818;
x_body=v2818;
}
const BV v2819=x_s; (void)v2819;
const BV v2820=b_field(v2819,4); (void)v2820;
const BV v2821=bt(","); (void)v2821;
const BV v2822=bb(b_cmp(v2820,v2821)==0); (void)v2822;
if(v2822.i){
const BV v2823=x_s; (void)v2823;
const BV v2824=f_advance(v2823); (void)v2824;
x_s=v2824;
}
const BV v2825=x_s; (void)v2825;
const BV v2826=f_skipEnds(v2825); (void)v2826;
x_s=v2826;
}
const BV v2827=x_body; (void)v2827;
const BV v2828=bt(""); (void)v2828;
const BV v2829=bb(b_cmp(v2827,v2828)==0); (void)v2829;
if(v2829.i){
const BV v2830=x_s; (void)v2830;
const BV v2831=f_fail(v2830); (void)v2831;
return v2831;
}
const BV v2832=x_title; (void)v2832;
const BV v2833=bt(" ("); (void)v2833;
const BV v2834=b_concat(v2832,v2833); (void)v2834;
const BV v2835=x_body; (void)v2835;
const BV v2836=b_concat(v2834,v2835); (void)v2836;
const BV v2837=bt(") "); (void)v2837;
const BV v2838=b_concat(v2836,v2837); (void)v2838;
const BV v2839=x_generics; (void)v2839;
const BV v2840=b_concat(v2838,v2839); (void)v2840;
BV x_fields=v2840; (void)x_fields;
const BV v2841=x_s; (void)v2841;
const BV v2842=bt("}"); (void)v2842;
const BV v2843=f_need(v2841, v2842); (void)v2843;
x_s=v2843;
const BV v2844=x_isRecord; (void)v2844;
if(v2844.i){
const BV v2845=x_s; (void)v2845;
const BV v2846=bt("RecordDecl"); (void)v2846;
const BV v2847=x_fields; (void)v2847;
const BV v2848=f_makeNode(v2845, v2846, v2847); (void)v2848;
return v2848;
}
const BV v2849=x_s; (void)v2849;
const BV v2850=bt("EnumDecl"); (void)v2850;
const BV v2851=x_fields; (void)v2851;
const BV v2852=f_makeNode(v2849, v2850, v2851); (void)v2852;
return v2852;
return bi(0);}
BV f_parseFn(BV x_input, BV x_mode){
(void)x_input;
(void)x_mode;
const BV v2853=x_input; (void)v2853;
BV x_s=v2853; (void)x_s;
const BV v2854=x_s; (void)v2854;
const BV v2855=b_field(v2854,4); (void)v2855;
const BV v2856=bt("async"); (void)v2856;
const BV v2857=bb(b_cmp(v2855,v2856)==0); (void)v2857;
BV x_asynchronous=v2857; (void)x_asynchronous;
const BV v2858=x_mode; (void)v2858;
const BV v2859=bt("FunctionDecl"); (void)v2859;
const BV v2860=bb(b_cmp(v2858,v2859)==0); (void)v2860;
BV v2861=v2860;
if(v2860.i){
const BV v2862=x_asynchronous; (void)v2862;
v2861=v2862;}
const BV v2863=v2861; (void)v2863;
if(v2863.i){
const BV v2864=x_s; (void)v2864;
const BV v2865=f_advance(v2864); (void)v2865;
x_s=v2865;
}
const BV v2866=x_mode; (void)v2866;
const BV v2867=bt("ExternDecl"); (void)v2867;
const BV v2868=bb(b_cmp(v2866,v2867)==0); (void)v2868;
if(v2868.i){
const BV v2869=x_s; (void)v2869;
const BV v2870=b_field(v2869,4); (void)v2870;
const BV v2871=bt("\"C\""); (void)v2871;
const BV v2872=bb(b_cmp(v2870,v2871)!=0); (void)v2872;
if(v2872.i){
const BV v2873=x_s; (void)v2873;
const BV v2874=f_fail(v2873); (void)v2874;
return v2874;
}
const BV v2875=x_s; (void)v2875;
const BV v2876=f_advance(v2875); (void)v2876;
x_s=v2876;
}
const BV v2877=x_mode; (void)v2877;
const BV v2878=bt("StageDecl"); (void)v2878;
const BV v2879=bb(b_cmp(v2877,v2878)!=0); (void)v2879;
if(v2879.i){
const BV v2880=x_s; (void)v2880;
const BV v2881=bt("fn"); (void)v2881;
const BV v2882=f_need(v2880, v2881); (void)v2882;
x_s=v2882;
}
const BV v2883=x_s; (void)v2883;
const BV v2884=b_field(v2883,4); (void)v2884;
BV x_title=v2884; (void)x_title;
const BV v2885=x_s; (void)v2885;
const BV v2886=f_nameToken(v2885); (void)v2886;
x_s=v2886;
const BV v2887=bt("()"); (void)v2887;
BV x_generics=v2887; (void)x_generics;
const BV v2888=x_mode; (void)v2888;
const BV v2889=bt("FunctionDecl"); (void)v2889;
const BV v2890=bb(b_cmp(v2888,v2889)==0); (void)v2890;
BV v2891=v2890;
if(v2890.i){
const BV v2892=x_s; (void)v2892;
const BV v2893=b_field(v2892,4); (void)v2893;
const BV v2894=bt("<"); (void)v2894;
const BV v2895=bb(b_cmp(v2893,v2894)==0); (void)v2895;
v2891=v2895;}
const BV v2896=v2891; (void)v2896;
if(v2896.i){
const BV v2897=x_s; (void)v2897;
const BV v2898=bt(">"); (void)v2898;
const BV v2899=bb(0); (void)v2899;
const BV v2900=f_names(v2897, v2898, v2899); (void)v2900;
x_s=v2900;
const BV v2901=x_s; (void)v2901;
const BV v2902=b_field(v2901,12); (void)v2902;
x_generics=v2902;
}
const BV v2903=x_s; (void)v2903;
const BV v2904=bb(0); (void)v2904;
const BV v2905=f_params(v2903, v2904); (void)v2905;
x_s=v2905;
const BV v2906=x_title; (void)v2906;
const BV v2907=bt(" "); (void)v2907;
const BV v2908=b_concat(v2906,v2907); (void)v2908;
const BV v2909=x_s; (void)v2909;
const BV v2910=b_field(v2909,12); (void)v2910;
const BV v2911=b_concat(v2908,v2910); (void)v2911;
const BV v2912=bt(" "); (void)v2912;
const BV v2913=b_concat(v2911,v2912); (void)v2913;
BV x_head=v2913; (void)x_head;
const BV v2914=x_s; (void)v2914;
const BV v2915=b_field(v2914,4); (void)v2915;
BV x_result=v2915; (void)x_result;
const BV v2916=x_mode; (void)v2916;
const BV v2917=bt("StageDecl"); (void)v2917;
const BV v2918=bb(b_cmp(v2916,v2917)==0); (void)v2918;
if(v2918.i){
const BV v2919=x_s; (void)v2919;
const BV v2920=bt("capacity"); (void)v2920;
const BV v2921=f_need(v2919, v2920); (void)v2921;
x_s=v2921;
const BV v2922=x_s; (void)v2922;
const BV v2923=b_field(v2922,3); (void)v2923;
const BV v2924=b_num("2"); (void)v2924;
const BV v2925=bb(b_cmp(v2923,v2924)!=0); (void)v2925;
BV v2926=v2925;
if(!v2925.i){
const BV v2927=x_s; (void)v2927;
const BV v2928=b_field(v2927,4); (void)v2928;
const BV v2929=bt("."); (void)v2929;
const BV v2930=b_text_contains(v2928, v2929); (void)v2930;
v2926=v2930;}
const BV v2931=v2926; (void)v2931;
BV v2932=v2931;
if(!v2931.i){
const BV v2933=x_s; (void)v2933;
const BV v2934=b_field(v2933,4); (void)v2934;
const BV v2935=bt("e"); (void)v2935;
const BV v2936=b_text_contains(v2934, v2935); (void)v2936;
v2932=v2936;}
const BV v2937=v2932; (void)v2937;
BV v2938=v2937;
if(!v2937.i){
const BV v2939=x_s; (void)v2939;
const BV v2940=b_field(v2939,4); (void)v2940;
const BV v2941=bt("E"); (void)v2941;
const BV v2942=b_text_contains(v2940, v2941); (void)v2942;
v2938=v2942;}
const BV v2943=v2938; (void)v2943;
if(v2943.i){
const BV v2944=x_s; (void)v2944;
const BV v2945=f_fail(v2944); (void)v2945;
return v2945;
}
const BV v2946=x_s; (void)v2946;
const BV v2947=b_field(v2946,4); (void)v2947;
x_result=v2947;
const BV v2948=x_s; (void)v2948;
const BV v2949=f_advance(v2948); (void)v2949;
x_s=v2949;
}else{
const BV v2950=x_s; (void)v2950;
const BV v2951=bt("->"); (void)v2951;
const BV v2952=f_need(v2950, v2951); (void)v2952;
const BV v2953=f_typeNode(v2952); (void)v2953;
x_s=v2953;
const BV v2954=x_s; (void)v2954;
const BV v2955=b_field(v2954,12); (void)v2955;
x_result=v2955;
}
const BV v2956=x_mode; (void)v2956;
const BV v2957=bt("InterfaceMethod"); (void)v2957;
const BV v2958=bb(b_cmp(v2956,v2957)==0); (void)v2958;
if(v2958.i){
const BV v2959=x_s; (void)v2959;
const BV v2960=x_mode; (void)v2960;
const BV v2961=x_head; (void)v2961;
const BV v2962=x_result; (void)v2962;
const BV v2963=b_concat(v2961,v2962); (void)v2963;
const BV v2964=f_makeNode(v2959, v2960, v2963); (void)v2964;
return v2964;
}
const BV v2965=x_mode; (void)v2965;
const BV v2966=bt("ExternDecl"); (void)v2966;
const BV v2967=bb(b_cmp(v2965,v2966)==0); (void)v2967;
if(v2967.i){
const BV v2968=x_s; (void)v2968;
const BV v2969=x_mode; (void)v2969;
const BV v2970=x_head; (void)v2970;
const BV v2971=x_result; (void)v2971;
const BV v2972=b_concat(v2970,v2971); (void)v2972;
const BV v2973=bt(" C (ffi) () ()"); (void)v2973;
const BV v2974=b_concat(v2972,v2973); (void)v2974;
const BV v2975=f_makeNode(v2968, v2969, v2974); (void)v2975;
return v2975;
}
const BV v2976=bt("()"); (void)v2976;
BV x_fx=v2976; (void)x_fx;
const BV v2977=x_s; (void)v2977;
const BV v2978=b_field(v2977,4); (void)v2978;
const BV v2979=bt("effects"); (void)v2979;
const BV v2980=bb(b_cmp(v2978,v2979)==0); (void)v2980;
BV x_effectsDeclared=v2980; (void)x_effectsDeclared;
const BV v2981=x_effectsDeclared; (void)v2981;
if(v2981.i){
const BV v2982=x_s; (void)v2982;
const BV v2983=f_advance(v2982); (void)v2983;
x_s=v2983;
const BV v2984=x_s; (void)v2984;
const BV v2985=b_field(v2984,4); (void)v2985;
const BV v2986=bt("{"); (void)v2986;
const BV v2987=bb(b_cmp(v2985,v2986)!=0); (void)v2987;
if(v2987.i){
const BV v2988=x_s; (void)v2988;
const BV v2989=f_fail(v2988); (void)v2989;
return v2989;
}
const BV v2990=x_s; (void)v2990;
const BV v2991=bt("}"); (void)v2991;
const BV v2992=bb(1); (void)v2992;
const BV v2993=f_names(v2990, v2991, v2992); (void)v2993;
x_s=v2993;
const BV v2994=x_s; (void)v2994;
const BV v2995=b_field(v2994,12); (void)v2995;
x_fx=v2995;
}
const BV v2996=x_mode; (void)v2996;
const BV v2997=bt("StageDecl"); (void)v2997;
const BV v2998=bb(b_cmp(v2996,v2997)==0); (void)v2998;
if(v2998.i){
const BV v2999=x_s; (void)v2999;
const BV v3000=f_parseBlock(v2999); (void)v3000;
x_s=v3000;
const BV v3001=x_s; (void)v3001;
const BV v3002=x_mode; (void)v3002;
const BV v3003=x_head; (void)v3003;
const BV v3004=x_result; (void)v3004;
const BV v3005=b_concat(v3003,v3004); (void)v3005;
const BV v3006=bt(" "); (void)v3006;
const BV v3007=b_concat(v3005,v3006); (void)v3007;
const BV v3008=x_fx; (void)v3008;
const BV v3009=b_concat(v3007,v3008); (void)v3009;
const BV v3010=bt(" "); (void)v3010;
const BV v3011=b_concat(v3009,v3010); (void)v3011;
const BV v3012=x_s; (void)v3012;
const BV v3013=b_field(v3012,12); (void)v3013;
const BV v3014=b_concat(v3011,v3013); (void)v3014;
const BV v3015=bt(" "); (void)v3015;
const BV v3016=b_concat(v3014,v3015); (void)v3016;
const BV v3017=x_effectsDeclared; (void)v3017;
const BV v3018=f_truth(v3017); (void)v3018;
const BV v3019=b_concat(v3016,v3018); (void)v3019;
const BV v3020=f_makeNode(v3001, v3002, v3019); (void)v3020;
return v3020;
}
const BV v3021=bt(""); (void)v3021;
BV x_constraints=v3021; (void)x_constraints;
const BV v3022=x_s; (void)v3022;
const BV v3023=b_field(v3022,4); (void)v3023;
const BV v3024=bt("where"); (void)v3024;
const BV v3025=bb(b_cmp(v3023,v3024)==0); (void)v3025;
if(v3025.i){
const BV v3026=x_s; (void)v3026;
const BV v3027=f_advance(v3026); (void)v3027;
x_s=v3027;
for(;;){
const BV v3028=x_s; (void)v3028;
const BV v3029=b_field(v3028,7); (void)v3029;
const BV v3030=b_num("0"); (void)v3030;
const BV v3031=bb(b_cmp(v3029,v3030)==0); (void)v3031;
if(!v3031.i)break;
const BV v3032=x_s; (void)v3032;
const BV v3033=b_field(v3032,4); (void)v3033;
BV x_param=v3033; (void)x_param;
const BV v3034=x_s; (void)v3034;
const BV v3035=f_nameToken(v3034); (void)v3035;
const BV v3036=bt(":"); (void)v3036;
const BV v3037=f_need(v3035, v3036); (void)v3037;
x_s=v3037;
for(;;){
const BV v3038=x_s; (void)v3038;
const BV v3039=b_field(v3038,7); (void)v3039;
const BV v3040=b_num("0"); (void)v3040;
const BV v3041=bb(b_cmp(v3039,v3040)==0); (void)v3041;
if(!v3041.i)break;
const BV v3042=x_constraints; (void)v3042;
const BV v3043=bt(" ("); (void)v3043;
const BV v3044=b_concat(v3042,v3043); (void)v3044;
const BV v3045=x_param; (void)v3045;
const BV v3046=b_concat(v3044,v3045); (void)v3046;
const BV v3047=bt(" "); (void)v3047;
const BV v3048=b_concat(v3046,v3047); (void)v3048;
const BV v3049=x_s; (void)v3049;
const BV v3050=b_field(v3049,4); (void)v3050;
const BV v3051=b_concat(v3048,v3050); (void)v3051;
const BV v3052=bt(")"); (void)v3052;
const BV v3053=b_concat(v3051,v3052); (void)v3053;
x_constraints=v3053;
const BV v3054=x_s; (void)v3054;
const BV v3055=f_nameToken(v3054); (void)v3055;
x_s=v3055;
const BV v3056=x_s; (void)v3056;
const BV v3057=b_field(v3056,4); (void)v3057;
const BV v3058=bt("+"); (void)v3058;
const BV v3059=bb(b_cmp(v3057,v3058)!=0); (void)v3059;
if(v3059.i){
break;
}
const BV v3060=x_s; (void)v3060;
const BV v3061=f_advance(v3060); (void)v3061;
x_s=v3061;
}
const BV v3062=x_s; (void)v3062;
const BV v3063=b_field(v3062,4); (void)v3063;
const BV v3064=bt(","); (void)v3064;
const BV v3065=bb(b_cmp(v3063,v3064)!=0); (void)v3065;
if(v3065.i){
break;
}
const BV v3066=x_s; (void)v3066;
const BV v3067=f_advance(v3066); (void)v3067;
x_s=v3067;
}
}
const BV v3068=x_s; (void)v3068;
const BV v3069=f_parseBlock(v3068); (void)v3069;
x_s=v3069;
const BV v3070=x_s; (void)v3070;
const BV v3071=x_mode; (void)v3071;
const BV v3072=x_head; (void)v3072;
const BV v3073=x_result; (void)v3073;
const BV v3074=b_concat(v3072,v3073); (void)v3074;
const BV v3075=bt(" "); (void)v3075;
const BV v3076=b_concat(v3074,v3075); (void)v3076;
const BV v3077=x_s; (void)v3077;
const BV v3078=b_field(v3077,12); (void)v3078;
const BV v3079=b_concat(v3076,v3078); (void)v3079;
const BV v3080=bt(" "); (void)v3080;
const BV v3081=b_concat(v3079,v3080); (void)v3081;
const BV v3082=x_generics; (void)v3082;
const BV v3083=b_concat(v3081,v3082); (void)v3083;
const BV v3084=bt(" "); (void)v3084;
const BV v3085=b_concat(v3083,v3084); (void)v3085;
const BV v3086=x_fx; (void)v3086;
const BV v3087=b_concat(v3085,v3086); (void)v3087;
const BV v3088=bt(" ("); (void)v3088;
const BV v3089=b_concat(v3087,v3088); (void)v3089;
const BV v3090=x_constraints; (void)v3090;
const BV v3091=b_concat(v3089,v3090); (void)v3091;
const BV v3092=bt(") "); (void)v3092;
const BV v3093=b_concat(v3091,v3092); (void)v3093;
const BV v3094=x_asynchronous; (void)v3094;
const BV v3095=f_truth(v3094); (void)v3095;
const BV v3096=b_concat(v3093,v3095); (void)v3096;
const BV v3097=bt(" "); (void)v3097;
const BV v3098=b_concat(v3096,v3097); (void)v3098;
const BV v3099=x_effectsDeclared; (void)v3099;
const BV v3100=f_truth(v3099); (void)v3100;
const BV v3101=b_concat(v3098,v3100); (void)v3101;
const BV v3102=f_makeNode(v3070, v3071, v3101); (void)v3102;
return v3102;
return bi(0);}
BV f_parseMethods(BV x_input, BV x_prototype){
(void)x_input;
(void)x_prototype;
const BV v3103=x_input; (void)v3103;
const BV v3104=f_nameToken(v3103); (void)v3104;
BV x_s=v3104; (void)x_s;
const BV v3105=x_input; (void)v3105;
const BV v3106=b_field(v3105,4); (void)v3106;
BV x_head=v3106; (void)x_head;
const BV v3107=bt("InterfaceMethod"); (void)v3107;
BV x_mode=v3107; (void)x_mode;
const BV v3108=bt("InterfaceDecl"); (void)v3108;
BV x_label=v3108; (void)x_label;
const BV v3109=x_prototype; (void)v3109;
const BV v3110=bb(!v3109.i); (void)v3110;
if(v3110.i){
const BV v3111=bt("ImplDecl"); (void)v3111;
x_label=v3111;
const BV v3112=bt("FunctionDecl"); (void)v3112;
x_mode=v3112;
const BV v3113=x_s; (void)v3113;
const BV v3114=b_field(v3113,4); (void)v3114;
const BV v3115=bt("for"); (void)v3115;
const BV v3116=bb(b_cmp(v3114,v3115)==0); (void)v3116;
if(v3116.i){
const BV v3117=x_s; (void)v3117;
const BV v3118=f_advance(v3117); (void)v3118;
const BV v3119=f_typeNode(v3118); (void)v3119;
x_s=v3119;
const BV v3120=x_head; (void)v3120;
const BV v3121=bt(" "); (void)v3121;
const BV v3122=b_concat(v3120,v3121); (void)v3122;
const BV v3123=x_s; (void)v3123;
const BV v3124=b_field(v3123,12); (void)v3124;
const BV v3125=b_concat(v3122,v3124); (void)v3125;
x_head=v3125;
}else{
const BV v3126=bt("~ (TypeName "); (void)v3126;
const BV v3127=x_head; (void)v3127;
const BV v3128=b_concat(v3126,v3127); (void)v3128;
const BV v3129=bt(" ())"); (void)v3129;
const BV v3130=b_concat(v3128,v3129); (void)v3130;
x_head=v3130;
}
}
const BV v3131=x_s; (void)v3131;
const BV v3132=bt("{"); (void)v3132;
const BV v3133=f_need(v3131, v3132); (void)v3133;
const BV v3134=f_skipEnds(v3133); (void)v3134;
x_s=v3134;
const BV v3135=bt(""); (void)v3135;
BV x_members=v3135; (void)x_members;
for(;;){
const BV v3136=x_s; (void)v3136;
const BV v3137=b_field(v3136,7); (void)v3137;
const BV v3138=b_num("0"); (void)v3138;
const BV v3139=bb(b_cmp(v3137,v3138)==0); (void)v3139;
BV v3140=v3139;
if(v3139.i){
const BV v3141=x_s; (void)v3141;
const BV v3142=b_field(v3141,4); (void)v3142;
const BV v3143=bt("}"); (void)v3143;
const BV v3144=bb(b_cmp(v3142,v3143)!=0); (void)v3144;
v3140=v3144;}
const BV v3145=v3140; (void)v3145;
if(!v3145.i)break;
const BV v3146=x_s; (void)v3146;
const BV v3147=x_mode; (void)v3147;
const BV v3148=f_parseFn(v3146, v3147); (void)v3148;
const BV v3149=f_skipEnds(v3148); (void)v3149;
x_s=v3149;
const BV v3150=x_members; (void)v3150;
const BV v3151=bt(" "); (void)v3151;
const BV v3152=b_concat(v3150,v3151); (void)v3152;
const BV v3153=x_s; (void)v3153;
const BV v3154=b_field(v3153,12); (void)v3154;
const BV v3155=b_concat(v3152,v3154); (void)v3155;
x_members=v3155;
}
const BV v3156=x_s; (void)v3156;
const BV v3157=bt("}"); (void)v3157;
const BV v3158=f_need(v3156, v3157); (void)v3158;
const BV v3159=x_label; (void)v3159;
const BV v3160=x_head; (void)v3160;
const BV v3161=bt(" ("); (void)v3161;
const BV v3162=b_concat(v3160,v3161); (void)v3162;
const BV v3163=x_members; (void)v3163;
const BV v3164=b_concat(v3162,v3163); (void)v3164;
const BV v3165=bt(")"); (void)v3165;
const BV v3166=b_concat(v3164,v3165); (void)v3166;
const BV v3167=f_makeNode(v3158, v3159, v3166); (void)v3167;
return v3167;
return bi(0);}
BV f_parseGraph(BV x_input){
(void)x_input;
const BV v3168=x_input; (void)v3168;
const BV v3169=b_field(v3168,4); (void)v3169;
BV x_title=v3169; (void)x_title;
const BV v3170=x_input; (void)v3170;
const BV v3171=f_nameToken(v3170); (void)v3171;
const BV v3172=bt("{"); (void)v3172;
const BV v3173=f_need(v3171, v3172); (void)v3173;
const BV v3174=f_skipEnds(v3173); (void)v3174;
BV x_s=v3174; (void)x_s;
const BV v3175=bt(""); (void)v3175;
BV x_edges=v3175; (void)x_edges;
for(;;){
const BV v3176=x_s; (void)v3176;
const BV v3177=b_field(v3176,7); (void)v3177;
const BV v3178=b_num("0"); (void)v3178;
const BV v3179=bb(b_cmp(v3177,v3178)==0); (void)v3179;
BV v3180=v3179;
if(v3179.i){
const BV v3181=x_s; (void)v3181;
const BV v3182=b_field(v3181,4); (void)v3182;
const BV v3183=bt("}"); (void)v3183;
const BV v3184=bb(b_cmp(v3182,v3183)!=0); (void)v3184;
v3180=v3184;}
const BV v3185=v3180; (void)v3185;
if(!v3185.i)break;
const BV v3186=x_s; (void)v3186;
const BV v3187=b_field(v3186,4); (void)v3187;
const BV v3188=bt("feedback"); (void)v3188;
const BV v3189=bb(b_cmp(v3187,v3188)==0); (void)v3189;
BV x_cycle=v3189; (void)x_cycle;
const BV v3190=x_cycle; (void)v3190;
if(v3190.i){
const BV v3191=x_s; (void)v3191;
const BV v3192=f_advance(v3191); (void)v3192;
x_s=v3192;
}
const BV v3193=x_s; (void)v3193;
const BV v3194=b_field(v3193,4); (void)v3194;
BV x_src=v3194; (void)x_src;
const BV v3195=x_s; (void)v3195;
const BV v3196=f_nameToken(v3195); (void)v3196;
const BV v3197=bt("->"); (void)v3197;
const BV v3198=f_need(v3196, v3197); (void)v3198;
x_s=v3198;
const BV v3199=x_edges; (void)v3199;
const BV v3200=bt(" ("); (void)v3200;
const BV v3201=b_concat(v3199,v3200); (void)v3201;
const BV v3202=x_src; (void)v3202;
const BV v3203=b_concat(v3201,v3202); (void)v3203;
const BV v3204=bt(" "); (void)v3204;
const BV v3205=b_concat(v3203,v3204); (void)v3205;
const BV v3206=x_s; (void)v3206;
const BV v3207=b_field(v3206,4); (void)v3207;
const BV v3208=b_concat(v3205,v3207); (void)v3208;
const BV v3209=bt(" "); (void)v3209;
const BV v3210=b_concat(v3208,v3209); (void)v3210;
const BV v3211=x_cycle; (void)v3211;
const BV v3212=f_truth(v3211); (void)v3212;
const BV v3213=b_concat(v3210,v3212); (void)v3213;
const BV v3214=bt(")"); (void)v3214;
const BV v3215=b_concat(v3213,v3214); (void)v3215;
x_edges=v3215;
const BV v3216=x_s; (void)v3216;
const BV v3217=f_nameToken(v3216); (void)v3217;
const BV v3218=f_skipEnds(v3217); (void)v3218;
x_s=v3218;
}
const BV v3219=x_s; (void)v3219;
const BV v3220=bt("}"); (void)v3220;
const BV v3221=f_need(v3219, v3220); (void)v3221;
const BV v3222=bt("PipelineDecl"); (void)v3222;
const BV v3223=x_title; (void)v3223;
const BV v3224=bt(" ("); (void)v3224;
const BV v3225=b_concat(v3223,v3224); (void)v3225;
const BV v3226=x_edges; (void)v3226;
const BV v3227=b_concat(v3225,v3226); (void)v3227;
const BV v3228=bt(")"); (void)v3228;
const BV v3229=b_concat(v3227,v3228); (void)v3229;
const BV v3230=f_makeNode(v3221, v3222, v3229); (void)v3230;
return v3230;
return bi(0);}
BV f_parsePath(BV x_input, BV x_mode){
(void)x_input;
(void)x_mode;
const BV v3231=x_input; (void)v3231;
BV x_s=v3231; (void)x_s;
const BV v3232=x_s; (void)v3232;
const BV v3233=b_field(v3232,4); (void)v3233;
BV x_path=v3233; (void)x_path;
const BV v3234=x_s; (void)v3234;
const BV v3235=b_field(v3234,4); (void)v3235;
BV x_last=v3235; (void)x_last;
const BV v3236=x_mode; (void)v3236;
const BV v3237=bt("py_import"); (void)v3237;
const BV v3238=bb(b_cmp(v3236,v3237)==0); (void)v3238;
BV v3239=v3238;
if(v3238.i){
const BV v3240=x_s; (void)v3240;
const BV v3241=b_field(v3240,3); (void)v3241;
const BV v3242=b_num("3"); (void)v3242;
const BV v3243=bb(b_cmp(v3241,v3242)==0); (void)v3243;
v3239=v3243;}
const BV v3244=v3239; (void)v3244;
BV v3245=v3244;
if(v3244.i){
const BV v3246=x_s; (void)v3246;
const BV v3247=b_field(v3246,4); (void)v3247;
const BV v3248=b_num("0"); (void)v3248;
const BV v3249=b_text_byte_at(v3247, v3248); (void)v3249;
const BV v3250=b_num("34"); (void)v3250;
const BV v3251=bb(b_cmp(v3249,v3250)==0); (void)v3251;
v3245=v3251;}
const BV v3252=v3245; (void)v3252;
if(v3252.i){
const BV v3253=x_s; (void)v3253;
const BV v3254=b_field(v3253,4); (void)v3254;
const BV v3255=b_num("1"); (void)v3255;
const BV v3256=x_s; (void)v3256;
const BV v3257=b_field(v3256,4); (void)v3257;
const BV v3258=b_text_len(v3257); (void)v3258;
const BV v3259=b_num("1"); (void)v3259;
const BV v3260=bi((int32_t)((uint32_t)v3258.i-(uint32_t)v3259.i)); (void)v3260;
const BV v3261=b_text_slice(v3254, v3255, v3260); (void)v3261;
x_last=v3261;
const BV v3262=b_num("0"); (void)v3262;
BV x_j=v3262; (void)x_j;
for(;;){
const BV v3263=x_j; (void)v3263;
const BV v3264=x_last; (void)v3264;
const BV v3265=b_text_len(v3264); (void)v3265;
const BV v3266=bb(b_cmp(v3263,v3265)<0); (void)v3266;
if(!v3266.i)break;
const BV v3267=x_last; (void)v3267;
const BV v3268=x_j; (void)v3268;
const BV v3269=b_text_byte_at(v3267, v3268); (void)v3269;
const BV v3270=b_num("46"); (void)v3270;
const BV v3271=bb(b_cmp(v3269,v3270)==0); (void)v3271;
if(v3271.i){
const BV v3272=x_last; (void)v3272;
const BV v3273=x_j; (void)v3273;
const BV v3274=b_num("1"); (void)v3274;
const BV v3275=bi((int32_t)((uint32_t)v3273.i+(uint32_t)v3274.i)); (void)v3275;
const BV v3276=x_last; (void)v3276;
const BV v3277=b_text_len(v3276); (void)v3277;
const BV v3278=b_text_slice(v3272, v3275, v3277); (void)v3278;
x_last=v3278;
const BV v3279=b_num("0"); (void)v3279;
x_j=v3279;
}else{
const BV v3280=x_j; (void)v3280;
const BV v3281=b_num("1"); (void)v3281;
const BV v3282=bi((int32_t)((uint32_t)v3280.i+(uint32_t)v3281.i)); (void)v3282;
x_j=v3282;
}
}
const BV v3283=x_s; (void)v3283;
const BV v3284=f_advance(v3283); (void)v3284;
x_s=v3284;
}else{
const BV v3285=x_s; (void)v3285;
const BV v3286=f_nameToken(v3285); (void)v3286;
x_s=v3286;
for(;;){
const BV v3287=x_s; (void)v3287;
const BV v3288=b_field(v3287,4); (void)v3288;
const BV v3289=bt("."); (void)v3289;
const BV v3290=bb(b_cmp(v3288,v3289)==0); (void)v3290;
BV v3291=v3290;
if(v3290.i){
const BV v3292=x_s; (void)v3292;
const BV v3293=b_field(v3292,7); (void)v3293;
const BV v3294=b_num("0"); (void)v3294;
const BV v3295=bb(b_cmp(v3293,v3294)==0); (void)v3295;
v3291=v3295;}
const BV v3296=v3291; (void)v3296;
if(!v3296.i)break;
const BV v3297=x_s; (void)v3297;
const BV v3298=f_advance(v3297); (void)v3298;
x_s=v3298;
const BV v3299=x_path; (void)v3299;
const BV v3300=bt("."); (void)v3300;
const BV v3301=b_concat(v3299,v3300); (void)v3301;
const BV v3302=x_s; (void)v3302;
const BV v3303=b_field(v3302,4); (void)v3303;
const BV v3304=b_concat(v3301,v3303); (void)v3304;
x_path=v3304;
const BV v3305=x_s; (void)v3305;
const BV v3306=b_field(v3305,4); (void)v3306;
x_last=v3306;
const BV v3307=x_s; (void)v3307;
const BV v3308=f_nameToken(v3307); (void)v3308;
x_s=v3308;
}
}
const BV v3309=x_mode; (void)v3309;
const BV v3310=bt("module"); (void)v3310;
const BV v3311=bb(b_cmp(v3309,v3310)==0); (void)v3311;
if(v3311.i){
const BV v3312=x_path; (void)v3312;
x_s=b_with(x_s,12,v3312);
const BV v3313=x_s; (void)v3313;
return v3313;
}
const BV v3314=bt("~"); (void)v3314;
BV x_alias=v3314; (void)x_alias;
const BV v3315=x_mode; (void)v3315;
const BV v3316=bt("py_import"); (void)v3316;
const BV v3317=bb(b_cmp(v3315,v3316)==0); (void)v3317;
if(v3317.i){
const BV v3318=x_last; (void)v3318;
x_alias=v3318;
}
const BV v3319=x_s; (void)v3319;
const BV v3320=b_field(v3319,4); (void)v3320;
const BV v3321=bt("as"); (void)v3321;
const BV v3322=bb(b_cmp(v3320,v3321)==0); (void)v3322;
if(v3322.i){
const BV v3323=x_s; (void)v3323;
const BV v3324=f_advance(v3323); (void)v3324;
x_s=v3324;
const BV v3325=x_s; (void)v3325;
const BV v3326=b_field(v3325,4); (void)v3326;
x_alias=v3326;
const BV v3327=x_s; (void)v3327;
const BV v3328=f_nameToken(v3327); (void)v3328;
x_s=v3328;
}
const BV v3329=x_mode; (void)v3329;
const BV v3330=bt("py_import"); (void)v3330;
const BV v3331=bb(b_cmp(v3329,v3330)==0); (void)v3331;
if(v3331.i){
const BV v3332=x_alias; (void)v3332;
const BV v3333=b_num("0"); (void)v3333;
const BV v3334=b_text_byte_at(v3332, v3333); (void)v3334;
const BV v3335=f_letter(v3334); (void)v3335;
const BV v3336=bb(!v3335.i); (void)v3336;
if(v3336.i){
const BV v3337=x_s; (void)v3337;
const BV v3338=f_fail(v3337); (void)v3338;
return v3338;
}
const BV v3340=b_num("1"); (void)v3340;
const BV v3341=x_alias; (void)v3341;
const BV v3342=b_text_len(v3341); (void)v3342;
for(int v3339=v3340.i;v3339<v3342.i;v3339++){
BV x_k=bi(v3339); (void)x_k;
const BV v3343=x_alias; (void)v3343;
const BV v3344=x_k; (void)v3344;
const BV v3345=b_text_byte_at(v3343, v3344); (void)v3345;
const BV v3346=f_ident(v3345); (void)v3346;
const BV v3347=bb(!v3346.i); (void)v3347;
if(v3347.i){
const BV v3348=x_s; (void)v3348;
const BV v3349=f_fail(v3348); (void)v3349;
return v3349;
}
}
const BV v3350=x_s; (void)v3350;
const BV v3351=bt("PyImportDecl"); (void)v3351;
const BV v3352=x_path; (void)v3352;
const BV v3353=bt(" "); (void)v3353;
const BV v3354=b_concat(v3352,v3353); (void)v3354;
const BV v3355=x_alias; (void)v3355;
const BV v3356=b_concat(v3354,v3355); (void)v3356;
const BV v3357=f_makeNode(v3350, v3351, v3356); (void)v3357;
return v3357;
}
const BV v3358=x_s; (void)v3358;
const BV v3359=bt("ImportDecl"); (void)v3359;
const BV v3360=x_path; (void)v3360;
const BV v3361=bt(" "); (void)v3361;
const BV v3362=b_concat(v3360,v3361); (void)v3362;
const BV v3363=x_alias; (void)v3363;
const BV v3364=b_concat(v3362,v3363); (void)v3364;
const BV v3365=f_makeNode(v3358, v3359, v3364); (void)v3365;
return v3365;
return bi(0);}
BV f_parse(BV x_src){
(void)x_src;
BV v3366=b_group(B_RECORD,15);
const BV v3367=x_src; (void)v3367;
v3366.items[0]=v3367;
const BV v3368=b_num("0"); (void)v3368;
v3366.items[1]=v3368;
const BV v3369=b_num("1"); (void)v3369;
v3366.items[2]=v3369;
const BV v3370=b_num("0"); (void)v3370;
v3366.items[3]=v3370;
const BV v3371=bt(""); (void)v3371;
v3366.items[4]=v3371;
const BV v3372=b_num("1"); (void)v3372;
v3366.items[5]=v3372;
const BV v3373=b_num("0"); (void)v3373;
v3366.items[6]=v3373;
const BV v3374=b_num("0"); (void)v3374;
v3366.items[7]=v3374;
const BV v3375=b_num("0"); (void)v3375;
v3366.items[8]=v3375;
const BV v3376=b_num("0"); (void)v3376;
v3366.items[9]=v3376;
const BV v3377=b_num("0"); (void)v3377;
v3366.items[10]=v3377;
const BV v3378=b_num("0"); (void)v3378;
v3366.items[11]=v3378;
const BV v3379=bt(""); (void)v3379;
v3366.items[12]=v3379;
const BV v3380=bt(""); (void)v3380;
v3366.items[13]=v3380;
const BV v3381=bt(""); (void)v3381;
v3366.items[14]=v3381;
const BV v3382=v3366; (void)v3382;
BV x_s=v3382; (void)x_s;
const BV v3383=bt(""); (void)v3383;
BV x_functions=v3383; (void)x_functions;
const BV v3384=bt(""); (void)v3384;
BV x_rows=v3384; (void)x_rows;
const BV v3385=bt(""); (void)v3385;
BV x_variants=v3385; (void)x_variants;
const BV v3386=bt("~"); (void)v3386;
BV x_moduleName=v3386; (void)x_moduleName;
const BV v3387=bt(""); (void)v3387;
BV x_imports=v3387; (void)x_imports;
const BV v3388=bt(""); (void)v3388;
BV x_aliases=v3388; (void)x_aliases;
const BV v3389=bt(""); (void)v3389;
BV x_interfaces=v3389; (void)x_interfaces;
const BV v3390=bt(""); (void)v3390;
BV x_implementations=v3390; (void)x_implementations;
const BV v3391=bt(""); (void)v3391;
BV x_stages=v3391; (void)x_stages;
const BV v3392=bt(""); (void)v3392;
BV x_graphs=v3392; (void)x_graphs;
const BV v3393=bt(""); (void)v3393;
BV x_foreign=v3393; (void)x_foreign;
const BV v3394=bt(""); (void)v3394;
BV x_pythonImports=v3394; (void)x_pythonImports;
const BV v3395=x_s; (void)v3395;
const BV v3396=f_advance(v3395); (void)v3396;
const BV v3397=f_skipEnds(v3396); (void)v3397;
x_s=v3397;
for(;;){
const BV v3398=x_s; (void)v3398;
const BV v3399=b_field(v3398,3); (void)v3399;
const BV v3400=b_num("0"); (void)v3400;
const BV v3401=bb(b_cmp(v3399,v3400)>0); (void)v3401;
BV v3402=v3401;
if(v3401.i){
const BV v3403=x_s; (void)v3403;
const BV v3404=b_field(v3403,7); (void)v3404;
const BV v3405=b_num("0"); (void)v3405;
const BV v3406=bb(b_cmp(v3404,v3405)==0); (void)v3406;
v3402=v3406;}
const BV v3407=v3402; (void)v3407;
if(!v3407.i)break;
const BV v3408=x_s; (void)v3408;
const BV v3409=b_field(v3408,4); (void)v3409;
BV x_w=v3409; (void)x_w;
const BV v3410=x_w; (void)v3410;
const BV v3411=bt("fn"); (void)v3411;
const BV v3412=bb(b_cmp(v3410,v3411)==0); (void)v3412;
BV v3413=v3412;
if(!v3412.i){
const BV v3414=x_w; (void)v3414;
const BV v3415=bt("async"); (void)v3415;
const BV v3416=bb(b_cmp(v3414,v3415)==0); (void)v3416;
v3413=v3416;}
const BV v3417=v3413; (void)v3417;
if(v3417.i){
const BV v3418=x_s; (void)v3418;
const BV v3419=bt("FunctionDecl"); (void)v3419;
const BV v3420=f_parseFn(v3418, v3419); (void)v3420;
x_s=v3420;
const BV v3421=x_functions; (void)v3421;
const BV v3422=bt(" "); (void)v3422;
const BV v3423=b_concat(v3421,v3422); (void)v3423;
const BV v3424=x_s; (void)v3424;
const BV v3425=b_field(v3424,12); (void)v3425;
const BV v3426=b_concat(v3423,v3425); (void)v3426;
x_functions=v3426;
const BV v3427=x_s; (void)v3427;
const BV v3428=b_field(v3427,8); (void)v3428;
const BV v3429=b_num("1"); (void)v3429;
const BV v3430=bi((int32_t)((uint32_t)v3428.i+(uint32_t)v3429.i)); (void)v3430;
x_s=b_with(x_s,8,v3430);
}else{
const BV v3431=x_w; (void)v3431;
const BV v3432=bt("record"); (void)v3432;
const BV v3433=bb(b_cmp(v3431,v3432)==0); (void)v3433;
if(v3433.i){
const BV v3434=x_s; (void)v3434;
const BV v3435=f_advance(v3434); (void)v3435;
const BV v3436=bb(1); (void)v3436;
const BV v3437=f_declarationType(v3435, v3436); (void)v3437;
x_s=v3437;
const BV v3438=x_rows; (void)v3438;
const BV v3439=bt(" "); (void)v3439;
const BV v3440=b_concat(v3438,v3439); (void)v3440;
const BV v3441=x_s; (void)v3441;
const BV v3442=b_field(v3441,12); (void)v3442;
const BV v3443=b_concat(v3440,v3442); (void)v3443;
x_rows=v3443;
const BV v3444=x_s; (void)v3444;
const BV v3445=b_field(v3444,9); (void)v3445;
const BV v3446=b_num("1"); (void)v3446;
const BV v3447=bi((int32_t)((uint32_t)v3445.i+(uint32_t)v3446.i)); (void)v3447;
x_s=b_with(x_s,9,v3447);
}else{
const BV v3448=x_w; (void)v3448;
const BV v3449=bt("enum"); (void)v3449;
const BV v3450=bb(b_cmp(v3448,v3449)==0); (void)v3450;
if(v3450.i){
const BV v3451=x_s; (void)v3451;
const BV v3452=f_advance(v3451); (void)v3452;
const BV v3453=bb(0); (void)v3453;
const BV v3454=f_declarationType(v3452, v3453); (void)v3454;
x_s=v3454;
const BV v3455=x_variants; (void)v3455;
const BV v3456=bt(" "); (void)v3456;
const BV v3457=b_concat(v3455,v3456); (void)v3457;
const BV v3458=x_s; (void)v3458;
const BV v3459=b_field(v3458,12); (void)v3459;
const BV v3460=b_concat(v3457,v3459); (void)v3460;
x_variants=v3460;
const BV v3461=x_s; (void)v3461;
const BV v3462=b_field(v3461,10); (void)v3462;
const BV v3463=b_num("1"); (void)v3463;
const BV v3464=bi((int32_t)((uint32_t)v3462.i+(uint32_t)v3463.i)); (void)v3464;
x_s=b_with(x_s,10,v3464);
}else{
const BV v3465=x_w; (void)v3465;
const BV v3466=bt("type"); (void)v3466;
const BV v3467=bb(b_cmp(v3465,v3466)==0); (void)v3467;
if(v3467.i){
const BV v3468=x_s; (void)v3468;
const BV v3469=f_advance(v3468); (void)v3469;
x_s=v3469;
const BV v3470=x_s; (void)v3470;
const BV v3471=b_field(v3470,4); (void)v3471;
BV x_title=v3471; (void)x_title;
const BV v3472=x_s; (void)v3472;
const BV v3473=f_nameToken(v3472); (void)v3473;
const BV v3474=bt("="); (void)v3474;
const BV v3475=f_need(v3473, v3474); (void)v3475;
const BV v3476=f_typeNode(v3475); (void)v3476;
x_s=v3476;
const BV v3477=x_aliases; (void)v3477;
const BV v3478=bt(" (TypeAliasDecl "); (void)v3478;
const BV v3479=b_concat(v3477,v3478); (void)v3479;
const BV v3480=x_title; (void)v3480;
const BV v3481=b_concat(v3479,v3480); (void)v3481;
const BV v3482=bt(" "); (void)v3482;
const BV v3483=b_concat(v3481,v3482); (void)v3483;
const BV v3484=x_s; (void)v3484;
const BV v3485=b_field(v3484,12); (void)v3485;
const BV v3486=b_concat(v3483,v3485); (void)v3486;
const BV v3487=bt(")"); (void)v3487;
const BV v3488=b_concat(v3486,v3487); (void)v3488;
x_aliases=v3488;
}else{
const BV v3489=x_w; (void)v3489;
const BV v3490=bt("module"); (void)v3490;
const BV v3491=bb(b_cmp(v3489,v3490)==0); (void)v3491;
BV v3492=v3491;
if(!v3491.i){
const BV v3493=x_w; (void)v3493;
const BV v3494=bt("import"); (void)v3494;
const BV v3495=bb(b_cmp(v3493,v3494)==0); (void)v3495;
v3492=v3495;}
const BV v3496=v3492; (void)v3496;
BV v3497=v3496;
if(!v3496.i){
const BV v3498=x_w; (void)v3498;
const BV v3499=bt("py_import"); (void)v3499;
const BV v3500=bb(b_cmp(v3498,v3499)==0); (void)v3500;
v3497=v3500;}
const BV v3501=v3497; (void)v3501;
if(v3501.i){
const BV v3502=x_s; (void)v3502;
const BV v3503=f_advance(v3502); (void)v3503;
const BV v3504=x_w; (void)v3504;
const BV v3505=f_parsePath(v3503, v3504); (void)v3505;
x_s=v3505;
const BV v3506=x_w; (void)v3506;
const BV v3507=bt("module"); (void)v3507;
const BV v3508=bb(b_cmp(v3506,v3507)==0); (void)v3508;
if(v3508.i){
const BV v3509=x_s; (void)v3509;
const BV v3510=b_field(v3509,12); (void)v3510;
x_moduleName=v3510;
}else{
const BV v3511=x_w; (void)v3511;
const BV v3512=bt("import"); (void)v3512;
const BV v3513=bb(b_cmp(v3511,v3512)==0); (void)v3513;
if(v3513.i){
const BV v3514=x_imports; (void)v3514;
const BV v3515=bt(" "); (void)v3515;
const BV v3516=b_concat(v3514,v3515); (void)v3516;
const BV v3517=x_s; (void)v3517;
const BV v3518=b_field(v3517,12); (void)v3518;
const BV v3519=b_concat(v3516,v3518); (void)v3519;
x_imports=v3519;
}else{
const BV v3520=x_pythonImports; (void)v3520;
const BV v3521=bt(" "); (void)v3521;
const BV v3522=b_concat(v3520,v3521); (void)v3522;
const BV v3523=x_s; (void)v3523;
const BV v3524=b_field(v3523,12); (void)v3524;
const BV v3525=b_concat(v3522,v3524); (void)v3525;
x_pythonImports=v3525;
}
}
}else{
const BV v3526=x_w; (void)v3526;
const BV v3527=bt("interface"); (void)v3527;
const BV v3528=bb(b_cmp(v3526,v3527)==0); (void)v3528;
if(v3528.i){
const BV v3529=x_s; (void)v3529;
const BV v3530=f_advance(v3529); (void)v3530;
const BV v3531=bb(1); (void)v3531;
const BV v3532=f_parseMethods(v3530, v3531); (void)v3532;
x_s=v3532;
const BV v3533=x_interfaces; (void)v3533;
const BV v3534=bt(" "); (void)v3534;
const BV v3535=b_concat(v3533,v3534); (void)v3535;
const BV v3536=x_s; (void)v3536;
const BV v3537=b_field(v3536,12); (void)v3537;
const BV v3538=b_concat(v3535,v3537); (void)v3538;
x_interfaces=v3538;
}else{
const BV v3539=x_w; (void)v3539;
const BV v3540=bt("impl"); (void)v3540;
const BV v3541=bb(b_cmp(v3539,v3540)==0); (void)v3541;
if(v3541.i){
const BV v3542=x_s; (void)v3542;
const BV v3543=f_advance(v3542); (void)v3543;
const BV v3544=bb(0); (void)v3544;
const BV v3545=f_parseMethods(v3543, v3544); (void)v3545;
x_s=v3545;
const BV v3546=x_implementations; (void)v3546;
const BV v3547=bt(" "); (void)v3547;
const BV v3548=b_concat(v3546,v3547); (void)v3548;
const BV v3549=x_s; (void)v3549;
const BV v3550=b_field(v3549,12); (void)v3550;
const BV v3551=b_concat(v3548,v3550); (void)v3551;
x_implementations=v3551;
}else{
const BV v3552=x_w; (void)v3552;
const BV v3553=bt("stage"); (void)v3553;
const BV v3554=bb(b_cmp(v3552,v3553)==0); (void)v3554;
if(v3554.i){
const BV v3555=x_s; (void)v3555;
const BV v3556=f_advance(v3555); (void)v3556;
const BV v3557=bt("StageDecl"); (void)v3557;
const BV v3558=f_parseFn(v3556, v3557); (void)v3558;
x_s=v3558;
const BV v3559=x_stages; (void)v3559;
const BV v3560=bt(" "); (void)v3560;
const BV v3561=b_concat(v3559,v3560); (void)v3561;
const BV v3562=x_s; (void)v3562;
const BV v3563=b_field(v3562,12); (void)v3563;
const BV v3564=b_concat(v3561,v3563); (void)v3564;
x_stages=v3564;
}else{
const BV v3565=x_w; (void)v3565;
const BV v3566=bt("pipeline"); (void)v3566;
const BV v3567=bb(b_cmp(v3565,v3566)==0); (void)v3567;
if(v3567.i){
const BV v3568=x_s; (void)v3568;
const BV v3569=f_advance(v3568); (void)v3569;
const BV v3570=f_parseGraph(v3569); (void)v3570;
x_s=v3570;
const BV v3571=x_graphs; (void)v3571;
const BV v3572=bt(" "); (void)v3572;
const BV v3573=b_concat(v3571,v3572); (void)v3573;
const BV v3574=x_s; (void)v3574;
const BV v3575=b_field(v3574,12); (void)v3575;
const BV v3576=b_concat(v3573,v3575); (void)v3576;
x_graphs=v3576;
const BV v3577=x_s; (void)v3577;
const BV v3578=b_field(v3577,11); (void)v3578;
const BV v3579=b_num("1"); (void)v3579;
const BV v3580=bi((int32_t)((uint32_t)v3578.i+(uint32_t)v3579.i)); (void)v3580;
x_s=b_with(x_s,11,v3580);
}else{
const BV v3581=x_w; (void)v3581;
const BV v3582=bt("extern"); (void)v3582;
const BV v3583=bb(b_cmp(v3581,v3582)==0); (void)v3583;
if(v3583.i){
const BV v3584=x_s; (void)v3584;
const BV v3585=f_advance(v3584); (void)v3585;
const BV v3586=bt("ExternDecl"); (void)v3586;
const BV v3587=f_parseFn(v3585, v3586); (void)v3587;
x_s=v3587;
const BV v3588=x_foreign; (void)v3588;
const BV v3589=bt(" "); (void)v3589;
const BV v3590=b_concat(v3588,v3589); (void)v3590;
const BV v3591=x_s; (void)v3591;
const BV v3592=b_field(v3591,12); (void)v3592;
const BV v3593=b_concat(v3590,v3592); (void)v3593;
x_foreign=v3593;
}else{
const BV v3594=x_s; (void)v3594;
const BV v3595=f_fail(v3594); (void)v3595;
return v3595;
}
}
}
}
}
}
}
}
}
}
const BV v3596=x_s; (void)v3596;
const BV v3597=f_skipEnds(v3596); (void)v3597;
x_s=v3597;
}
const BV v3598=bt("("); (void)v3598;
const BV v3599=x_functions; (void)v3599;
const BV v3600=b_concat(v3598,v3599); (void)v3600;
const BV v3601=bt(") ("); (void)v3601;
const BV v3602=b_concat(v3600,v3601); (void)v3602;
const BV v3603=x_rows; (void)v3603;
const BV v3604=b_concat(v3602,v3603); (void)v3604;
const BV v3605=bt(") ("); (void)v3605;
const BV v3606=b_concat(v3604,v3605); (void)v3606;
const BV v3607=x_variants; (void)v3607;
const BV v3608=b_concat(v3606,v3607); (void)v3608;
const BV v3609=bt(") "); (void)v3609;
const BV v3610=b_concat(v3608,v3609); (void)v3610;
const BV v3611=x_moduleName; (void)v3611;
const BV v3612=b_concat(v3610,v3611); (void)v3612;
const BV v3613=bt(" ("); (void)v3613;
const BV v3614=b_concat(v3612,v3613); (void)v3614;
const BV v3615=x_imports; (void)v3615;
const BV v3616=b_concat(v3614,v3615); (void)v3616;
const BV v3617=bt(") ("); (void)v3617;
const BV v3618=b_concat(v3616,v3617); (void)v3618;
const BV v3619=x_aliases; (void)v3619;
const BV v3620=b_concat(v3618,v3619); (void)v3620;
const BV v3621=bt(")"); (void)v3621;
const BV v3622=b_concat(v3620,v3621); (void)v3622;
BV x_first=v3622; (void)x_first;
const BV v3623=bt("("); (void)v3623;
const BV v3624=x_interfaces; (void)v3624;
const BV v3625=b_concat(v3623,v3624); (void)v3625;
const BV v3626=bt(") ("); (void)v3626;
const BV v3627=b_concat(v3625,v3626); (void)v3627;
const BV v3628=x_implementations; (void)v3628;
const BV v3629=b_concat(v3627,v3628); (void)v3629;
const BV v3630=bt(") ("); (void)v3630;
const BV v3631=b_concat(v3629,v3630); (void)v3631;
const BV v3632=x_stages; (void)v3632;
const BV v3633=b_concat(v3631,v3632); (void)v3633;
const BV v3634=bt(") ("); (void)v3634;
const BV v3635=b_concat(v3633,v3634); (void)v3635;
const BV v3636=x_graphs; (void)v3636;
const BV v3637=b_concat(v3635,v3636); (void)v3637;
const BV v3638=bt(") ("); (void)v3638;
const BV v3639=b_concat(v3637,v3638); (void)v3639;
const BV v3640=x_foreign; (void)v3640;
const BV v3641=b_concat(v3639,v3640); (void)v3641;
const BV v3642=bt(") ("); (void)v3642;
const BV v3643=b_concat(v3641,v3642); (void)v3643;
const BV v3644=x_pythonImports; (void)v3644;
const BV v3645=b_concat(v3643,v3644); (void)v3645;
const BV v3646=bt(")"); (void)v3646;
const BV v3647=b_concat(v3645,v3646); (void)v3647;
BV x_rest=v3647; (void)x_rest;
const BV v3648=x_s; (void)v3648;
const BV v3649=bt("Program"); (void)v3649;
const BV v3650=x_first; (void)v3650;
const BV v3651=bt(" "); (void)v3651;
const BV v3652=b_concat(v3650,v3651); (void)v3652;
const BV v3653=x_rest; (void)v3653;
const BV v3654=b_concat(v3652,v3653); (void)v3654;
const BV v3655=f_makeNode(v3648, v3649, v3654); (void)v3655;
return v3655;
return bi(0);}
BV f_intrinsic(BV x_w){
(void)x_w;
const BV v3656=x_w; (void)v3656;
const BV v3657=bt("print"); (void)v3657;
const BV v3658=bb(b_cmp(v3656,v3657)==0); (void)v3658;
if(v3658.i){
const BV v3659=bt("Fn<Any, Unit>"); (void)v3659;
return v3659;
}
const BV v3660=x_w; (void)v3660;
const BV v3661=bt("channel"); (void)v3661;
const BV v3662=bb(b_cmp(v3660,v3661)==0); (void)v3662;
if(v3662.i){
const BV v3663=bt("Fn<Int32, Channel<Any>>"); (void)v3663;
return v3663;
}
const BV v3664=x_w; (void)v3664;
const BV v3665=bt("send"); (void)v3665;
const BV v3666=bb(b_cmp(v3664,v3665)==0); (void)v3666;
if(v3666.i){
const BV v3667=bt("Fn<Channel<Any>, Any, Unit>"); (void)v3667;
return v3667;
}
const BV v3668=x_w; (void)v3668;
const BV v3669=bt("recv"); (void)v3669;
const BV v3670=bb(b_cmp(v3668,v3669)==0); (void)v3670;
if(v3670.i){
const BV v3671=bt("Fn<Channel<Any>, Any>"); (void)v3671;
return v3671;
}
const BV v3672=x_w; (void)v3672;
const BV v3673=bt("recv_cancel"); (void)v3673;
const BV v3674=bb(b_cmp(v3672,v3673)==0); (void)v3674;
if(v3674.i){
const BV v3675=bt("Fn<Channel<Any>, CancelToken, Option<Any>>"); (void)v3675;
return v3675;
}
const BV v3676=x_w; (void)v3676;
const BV v3677=bt("select"); (void)v3677;
const BV v3678=bb(b_cmp(v3676,v3677)==0); (void)v3678;
if(v3678.i){
const BV v3679=bt("Fn<Channel<Any>, Option<Any>>"); (void)v3679;
return v3679;
}
const BV v3680=x_w; (void)v3680;
const BV v3681=bt("close"); (void)v3681;
const BV v3682=bb(b_cmp(v3680,v3681)==0); (void)v3682;
if(v3682.i){
const BV v3683=bt("Fn<Channel<Any>, Unit>"); (void)v3683;
return v3683;
}
const BV v3684=x_w; (void)v3684;
const BV v3685=bt("len"); (void)v3685;
const BV v3686=bb(b_cmp(v3684,v3685)==0); (void)v3686;
if(v3686.i){
const BV v3687=bt("Fn<Array<Any>, Int32>"); (void)v3687;
return v3687;
}
const BV v3688=x_w; (void)v3688;
const BV v3689=bt("some"); (void)v3689;
const BV v3690=bb(b_cmp(v3688,v3689)==0); (void)v3690;
if(v3690.i){
const BV v3691=bt("Fn<Any, Option<Any>>"); (void)v3691;
return v3691;
}
const BV v3692=x_w; (void)v3692;
const BV v3693=bt("none"); (void)v3693;
const BV v3694=bb(b_cmp(v3692,v3693)==0); (void)v3694;
if(v3694.i){
const BV v3695=bt("Fn<Option<Any>>"); (void)v3695;
return v3695;
}
const BV v3696=x_w; (void)v3696;
const BV v3697=bt("ok"); (void)v3697;
const BV v3698=bb(b_cmp(v3696,v3697)==0); (void)v3698;
if(v3698.i){
const BV v3699=bt("Fn<Any, Result<Any, Any>>"); (void)v3699;
return v3699;
}
const BV v3700=x_w; (void)v3700;
const BV v3701=bt("err"); (void)v3701;
const BV v3702=bb(b_cmp(v3700,v3701)==0); (void)v3702;
if(v3702.i){
const BV v3703=bt("Fn<Any, Result<Any, Any>>"); (void)v3703;
return v3703;
}
const BV v3704=x_w; (void)v3704;
const BV v3705=bt("is_some"); (void)v3705;
const BV v3706=bb(b_cmp(v3704,v3705)==0); (void)v3706;
if(v3706.i){
const BV v3707=bt("Fn<Option<Any>, Bool>"); (void)v3707;
return v3707;
}
const BV v3708=x_w; (void)v3708;
const BV v3709=bt("is_ok"); (void)v3709;
const BV v3710=bb(b_cmp(v3708,v3709)==0); (void)v3710;
if(v3710.i){
const BV v3711=bt("Fn<Result<Any, Any>, Bool>"); (void)v3711;
return v3711;
}
const BV v3712=x_w; (void)v3712;
const BV v3713=bt("unwrap"); (void)v3713;
const BV v3714=bb(b_cmp(v3712,v3713)==0); (void)v3714;
if(v3714.i){
const BV v3715=bt("Fn<Any, Any>"); (void)v3715;
return v3715;
}
const BV v3716=x_w; (void)v3716;
const BV v3717=bt("mutex"); (void)v3717;
const BV v3718=bb(b_cmp(v3716,v3717)==0); (void)v3718;
if(v3718.i){
const BV v3719=bt("Fn<Any, Mutex<Any>>"); (void)v3719;
return v3719;
}
const BV v3720=x_w; (void)v3720;
const BV v3721=bt("lock"); (void)v3721;
const BV v3722=bb(b_cmp(v3720,v3721)==0); (void)v3722;
if(v3722.i){
const BV v3723=bt("Fn<Mutex<Any>, Unit>"); (void)v3723;
return v3723;
}
const BV v3724=x_w; (void)v3724;
const BV v3725=bt("unlock"); (void)v3725;
const BV v3726=bb(b_cmp(v3724,v3725)==0); (void)v3726;
if(v3726.i){
const BV v3727=bt("Fn<Mutex<Any>, Unit>"); (void)v3727;
return v3727;
}
const BV v3728=x_w; (void)v3728;
const BV v3729=bt("mutex_get"); (void)v3729;
const BV v3730=bb(b_cmp(v3728,v3729)==0); (void)v3730;
if(v3730.i){
const BV v3731=bt("Fn<Mutex<Any>, Any>"); (void)v3731;
return v3731;
}
const BV v3732=x_w; (void)v3732;
const BV v3733=bt("mutex_set"); (void)v3733;
const BV v3734=bb(b_cmp(v3732,v3733)==0); (void)v3734;
if(v3734.i){
const BV v3735=bt("Fn<Mutex<Any>, Any, Unit>"); (void)v3735;
return v3735;
}
const BV v3736=x_w; (void)v3736;
const BV v3737=bt("atomic"); (void)v3737;
const BV v3738=bb(b_cmp(v3736,v3737)==0); (void)v3738;
if(v3738.i){
const BV v3739=bt("Fn<Any, Atomic<Any>>"); (void)v3739;
return v3739;
}
const BV v3740=x_w; (void)v3740;
const BV v3741=bt("atomic_load"); (void)v3741;
const BV v3742=bb(b_cmp(v3740,v3741)==0); (void)v3742;
if(v3742.i){
const BV v3743=bt("Fn<Atomic<Any>, Any>"); (void)v3743;
return v3743;
}
const BV v3744=x_w; (void)v3744;
const BV v3745=bt("atomic_store"); (void)v3745;
const BV v3746=bb(b_cmp(v3744,v3745)==0); (void)v3746;
if(v3746.i){
const BV v3747=bt("Fn<Atomic<Any>, Any, Unit>"); (void)v3747;
return v3747;
}
const BV v3748=x_w; (void)v3748;
const BV v3749=bt("atomic_add"); (void)v3749;
const BV v3750=bb(b_cmp(v3748,v3749)==0); (void)v3750;
if(v3750.i){
const BV v3751=bt("Fn<Atomic<Int32>, Int32, Int32>"); (void)v3751;
return v3751;
}
const BV v3752=x_w; (void)v3752;
const BV v3753=bt("cancel_token"); (void)v3753;
const BV v3754=bb(b_cmp(v3752,v3753)==0); (void)v3754;
if(v3754.i){
const BV v3755=bt("Fn<CancelToken>"); (void)v3755;
return v3755;
}
const BV v3756=x_w; (void)v3756;
const BV v3757=bt("cancel"); (void)v3757;
const BV v3758=bb(b_cmp(v3756,v3757)==0); (void)v3758;
if(v3758.i){
const BV v3759=bt("Fn<CancelToken, Unit>"); (void)v3759;
return v3759;
}
const BV v3760=x_w; (void)v3760;
const BV v3761=bt("is_cancelled"); (void)v3761;
const BV v3762=bb(b_cmp(v3760,v3761)==0); (void)v3762;
if(v3762.i){
const BV v3763=bt("Fn<CancelToken, Bool>"); (void)v3763;
return v3763;
}
const BV v3764=x_w; (void)v3764;
const BV v3765=bt("file_cap"); (void)v3765;
const BV v3766=bb(b_cmp(v3764,v3765)==0); (void)v3766;
if(v3766.i){
const BV v3767=bt("Fn<FileCap>"); (void)v3767;
return v3767;
}
const BV v3768=x_w; (void)v3768;
const BV v3769=bt("read_file"); (void)v3769;
const BV v3770=bb(b_cmp(v3768,v3769)==0); (void)v3770;
if(v3770.i){
const BV v3771=bt("Fn<FileCap, Text, Result<Text, Text>>"); (void)v3771;
return v3771;
}
const BV v3772=x_w; (void)v3772;
const BV v3773=bt("write_file"); (void)v3773;
const BV v3774=bb(b_cmp(v3772,v3773)==0); (void)v3774;
if(v3774.i){
const BV v3775=bt("Fn<FileCap, Text, Text, Result<Unit, Text>>"); (void)v3775;
return v3775;
}
const BV v3776=x_w; (void)v3776;
const BV v3777=bt("text_contains"); (void)v3777;
const BV v3778=bb(b_cmp(v3776,v3777)==0); (void)v3778;
if(v3778.i){
const BV v3779=bt("Fn<Text, Text, Bool>"); (void)v3779;
return v3779;
}
const BV v3780=x_w; (void)v3780;
const BV v3781=bt("bytes_from_text"); (void)v3781;
const BV v3782=bb(b_cmp(v3780,v3781)==0); (void)v3782;
if(v3782.i){
const BV v3783=bt("Fn<Text, Bytes>"); (void)v3783;
return v3783;
}
const BV v3784=x_w; (void)v3784;
const BV v3785=bt("bytes_slice"); (void)v3785;
const BV v3786=bb(b_cmp(v3784,v3785)==0); (void)v3786;
if(v3786.i){
const BV v3787=bt("Fn<Bytes, Int32, Int32, Bytes>"); (void)v3787;
return v3787;
}
const BV v3788=x_w; (void)v3788;
const BV v3789=bt("bytes_len"); (void)v3789;
const BV v3790=bb(b_cmp(v3788,v3789)==0); (void)v3790;
if(v3790.i){
const BV v3791=bt("Fn<Bytes, Int32>"); (void)v3791;
return v3791;
}
const BV v3792=x_w; (void)v3792;
const BV v3793=bt("bytes_at"); (void)v3793;
const BV v3794=bb(b_cmp(v3792,v3793)==0); (void)v3794;
if(v3794.i){
const BV v3795=bt("Fn<Bytes, Int32, Int32>"); (void)v3795;
return v3795;
}
const BV v3796=x_w; (void)v3796;
const BV v3797=bt("text_from_utf8"); (void)v3797;
const BV v3798=bb(b_cmp(v3796,v3797)==0); (void)v3798;
if(v3798.i){
const BV v3799=bt("Fn<Bytes, Result<Text, Text>>"); (void)v3799;
return v3799;
}
const BV v3800=x_w; (void)v3800;
const BV v3801=bt("text_len"); (void)v3801;
const BV v3802=bb(b_cmp(v3800,v3801)==0); (void)v3802;
if(v3802.i){
const BV v3803=bt("Fn<Text, Int32>"); (void)v3803;
return v3803;
}
const BV v3804=x_w; (void)v3804;
const BV v3805=bt("text_byte_at"); (void)v3805;
const BV v3806=bb(b_cmp(v3804,v3805)==0); (void)v3806;
if(v3806.i){
const BV v3807=bt("Fn<Text, Int32, Int32>"); (void)v3807;
return v3807;
}
const BV v3808=x_w; (void)v3808;
const BV v3809=bt("text_slice"); (void)v3809;
const BV v3810=bb(b_cmp(v3808,v3809)==0); (void)v3810;
if(v3810.i){
const BV v3811=bt("Fn<Text, Int32, Int32, Text>"); (void)v3811;
return v3811;
}
const BV v3812=x_w; (void)v3812;
const BV v3813=bt("text_split"); (void)v3813;
const BV v3814=bb(b_cmp(v3812,v3813)==0); (void)v3814;
if(v3814.i){
const BV v3815=bt("Fn<Text, Text, Array<Text>>"); (void)v3815;
return v3815;
}
const BV v3816=x_w; (void)v3816;
const BV v3817=bt("text_replace"); (void)v3817;
const BV v3818=bb(b_cmp(v3816,v3817)==0); (void)v3818;
if(v3818.i){
const BV v3819=bt("Fn<Text, Text, Text, Text>"); (void)v3819;
return v3819;
}
const BV v3820=x_w; (void)v3820;
const BV v3821=bt("text_join"); (void)v3821;
const BV v3822=bb(b_cmp(v3820,v3821)==0); (void)v3822;
if(v3822.i){
const BV v3823=bt("Fn<Array<Text>, Text, Text>"); (void)v3823;
return v3823;
}
const BV v3824=x_w; (void)v3824;
const BV v3825=bt("int_to_text"); (void)v3825;
const BV v3826=bb(b_cmp(v3824,v3825)==0); (void)v3826;
if(v3826.i){
const BV v3827=bt("Fn<Int32, Text>"); (void)v3827;
return v3827;
}
const BV v3828=x_w; (void)v3828;
const BV v3829=bt("program_args"); (void)v3829;
const BV v3830=bb(b_cmp(v3828,v3829)==0); (void)v3830;
if(v3830.i){
const BV v3831=bt("Fn<Array<Text>>"); (void)v3831;
return v3831;
}
const BV v3832=x_w; (void)v3832;
const BV v3833=bt("now_ms"); (void)v3833;
const BV v3834=bb(b_cmp(v3832,v3833)==0); (void)v3834;
if(v3834.i){
const BV v3835=bt("Fn<Int32>"); (void)v3835;
return v3835;
}
const BV v3836=x_w; (void)v3836;
const BV v3837=bt("sleep_ms"); (void)v3837;
const BV v3838=bb(b_cmp(v3836,v3837)==0); (void)v3838;
if(v3838.i){
const BV v3839=bt("Fn<Int32, Unit>"); (void)v3839;
return v3839;
}
const BV v3840=x_w; (void)v3840;
const BV v3841=bt("env_get"); (void)v3841;
const BV v3842=bb(b_cmp(v3840,v3841)==0); (void)v3842;
if(v3842.i){
const BV v3843=bt("Fn<Text, Option<Text>>"); (void)v3843;
return v3843;
}
const BV v3844=x_w; (void)v3844;
const BV v3845=bt("tcp_listen"); (void)v3845;
const BV v3846=bb(b_cmp(v3844,v3845)==0); (void)v3846;
if(v3846.i){
const BV v3847=bt("Fn<Text, Int32, Result<Int32, Text>>"); (void)v3847;
return v3847;
}
const BV v3848=x_w; (void)v3848;
const BV v3849=bt("tcp_listener_port"); (void)v3849;
const BV v3850=bb(b_cmp(v3848,v3849)==0); (void)v3850;
if(v3850.i){
const BV v3851=bt("Fn<Int32, Int32>"); (void)v3851;
return v3851;
}
const BV v3852=x_w; (void)v3852;
const BV v3853=bt("tcp_accept"); (void)v3853;
const BV v3854=bb(b_cmp(v3852,v3853)==0); (void)v3854;
if(v3854.i){
const BV v3855=bt("Fn<Int32, Result<Int32, Text>>"); (void)v3855;
return v3855;
}
const BV v3856=x_w; (void)v3856;
const BV v3857=bt("tcp_connect"); (void)v3857;
const BV v3858=bb(b_cmp(v3856,v3857)==0); (void)v3858;
if(v3858.i){
const BV v3859=bt("Fn<Text, Int32, Result<Int32, Text>>"); (void)v3859;
return v3859;
}
const BV v3860=x_w; (void)v3860;
const BV v3861=bt("tcp_read_bytes"); (void)v3861;
const BV v3862=bb(b_cmp(v3860,v3861)==0); (void)v3862;
if(v3862.i){
const BV v3863=bt("Fn<Int32, Int32, Result<Bytes, Text>>"); (void)v3863;
return v3863;
}
const BV v3864=x_w; (void)v3864;
const BV v3865=bt("tcp_write_bytes"); (void)v3865;
const BV v3866=bb(b_cmp(v3864,v3865)==0); (void)v3866;
if(v3866.i){
const BV v3867=bt("Fn<Int32, Bytes, Result<Int32, Text>>"); (void)v3867;
return v3867;
}
const BV v3868=x_w; (void)v3868;
const BV v3869=bt("tcp_read"); (void)v3869;
const BV v3870=bb(b_cmp(v3868,v3869)==0); (void)v3870;
if(v3870.i){
const BV v3871=bt("Fn<Int32, Int32, Result<Text, Text>>"); (void)v3871;
return v3871;
}
const BV v3872=x_w; (void)v3872;
const BV v3873=bt("tcp_write"); (void)v3873;
const BV v3874=bb(b_cmp(v3872,v3873)==0); (void)v3874;
if(v3874.i){
const BV v3875=bt("Fn<Int32, Text, Result<Int32, Text>>"); (void)v3875;
return v3875;
}
const BV v3876=x_w; (void)v3876;
const BV v3877=bt("tcp_close"); (void)v3877;
const BV v3878=bb(b_cmp(v3876,v3877)==0); (void)v3878;
if(v3878.i){
const BV v3879=bt("Fn<Int32, Unit>"); (void)v3879;
return v3879;
}
const BV v3880=x_w; (void)v3880;
const BV v3881=bt("map_get"); (void)v3881;
const BV v3882=bb(b_cmp(v3880,v3881)==0); (void)v3882;
if(v3882.i){
const BV v3883=bt("Fn<Map<Any, Any>, Any, Option<Any>>"); (void)v3883;
return v3883;
}
const BV v3884=x_w; (void)v3884;
const BV v3885=bt("map_contains"); (void)v3885;
const BV v3886=bb(b_cmp(v3884,v3885)==0); (void)v3886;
if(v3886.i){
const BV v3887=bt("Fn<Map<Any, Any>, Any, Bool>"); (void)v3887;
return v3887;
}
const BV v3888=bt(""); (void)v3888;
return v3888;
return bi(0);}
BV f_effectOf(BV x_w){
(void)x_w;
const BV v3889=x_w; (void)v3889;
const BV v3890=bt("file_cap"); (void)v3890;
const BV v3891=bb(b_cmp(v3889,v3890)==0); (void)v3891;
BV v3892=v3891;
if(!v3891.i){
const BV v3893=x_w; (void)v3893;
const BV v3894=bt("program_args"); (void)v3894;
const BV v3895=bb(b_cmp(v3893,v3894)==0); (void)v3895;
v3892=v3895;}
const BV v3896=v3892; (void)v3896;
if(v3896.i){
const BV v3897=bt("io"); (void)v3897;
return v3897;
}
const BV v3898=x_w; (void)v3898;
const BV v3899=bt("mutex"); (void)v3899;
const BV v3900=bb(b_cmp(v3898,v3899)==0); (void)v3900;
if(v3900.i){
const BV v3901=bt("concurrency"); (void)v3901;
return v3901;
}
const BV v3902=x_w; (void)v3902;
const BV v3903=bt("now_ms"); (void)v3903;
const BV v3904=bb(b_cmp(v3902,v3903)==0); (void)v3904;
if(v3904.i){
const BV v3905=bt("io"); (void)v3905;
return v3905;
}
const BV v3906=x_w; (void)v3906;
const BV v3907=bt("sleep_ms"); (void)v3907;
const BV v3908=bb(b_cmp(v3906,v3907)==0); (void)v3908;
if(v3908.i){
const BV v3909=bt("concurrency"); (void)v3909;
return v3909;
}
const BV v3910=x_w; (void)v3910;
const BV v3911=bt("env_get"); (void)v3911;
const BV v3912=bb(b_cmp(v3910,v3911)==0); (void)v3912;
if(v3912.i){
const BV v3913=bt("io"); (void)v3913;
return v3913;
}
const BV v3914=x_w; (void)v3914;
const BV v3915=bt("tcp_listen"); (void)v3915;
const BV v3916=bb(b_cmp(v3914,v3915)==0); (void)v3916;
if(v3916.i){
const BV v3917=bt("io"); (void)v3917;
return v3917;
}
const BV v3918=x_w; (void)v3918;
const BV v3919=bt("tcp_listener_port"); (void)v3919;
const BV v3920=bb(b_cmp(v3918,v3919)==0); (void)v3920;
if(v3920.i){
const BV v3921=bt("io"); (void)v3921;
return v3921;
}
const BV v3922=x_w; (void)v3922;
const BV v3923=bt("tcp_accept"); (void)v3923;
const BV v3924=bb(b_cmp(v3922,v3923)==0); (void)v3924;
if(v3924.i){
const BV v3925=bt("io"); (void)v3925;
return v3925;
}
const BV v3926=x_w; (void)v3926;
const BV v3927=bt("tcp_connect"); (void)v3927;
const BV v3928=bb(b_cmp(v3926,v3927)==0); (void)v3928;
if(v3928.i){
const BV v3929=bt("io"); (void)v3929;
return v3929;
}
const BV v3930=x_w; (void)v3930;
const BV v3931=bt("tcp_read_bytes"); (void)v3931;
const BV v3932=bb(b_cmp(v3930,v3931)==0); (void)v3932;
if(v3932.i){
const BV v3933=bt("io"); (void)v3933;
return v3933;
}
const BV v3934=x_w; (void)v3934;
const BV v3935=bt("tcp_write_bytes"); (void)v3935;
const BV v3936=bb(b_cmp(v3934,v3935)==0); (void)v3936;
if(v3936.i){
const BV v3937=bt("io"); (void)v3937;
return v3937;
}
const BV v3938=x_w; (void)v3938;
const BV v3939=bt("tcp_read"); (void)v3939;
const BV v3940=bb(b_cmp(v3938,v3939)==0); (void)v3940;
if(v3940.i){
const BV v3941=bt("io"); (void)v3941;
return v3941;
}
const BV v3942=x_w; (void)v3942;
const BV v3943=bt("tcp_write"); (void)v3943;
const BV v3944=bb(b_cmp(v3942,v3943)==0); (void)v3944;
if(v3944.i){
const BV v3945=bt("io"); (void)v3945;
return v3945;
}
const BV v3946=x_w; (void)v3946;
const BV v3947=bt("tcp_close"); (void)v3947;
const BV v3948=bb(b_cmp(v3946,v3947)==0); (void)v3948;
if(v3948.i){
const BV v3949=bt("io"); (void)v3949;
return v3949;
}
const BV v3950=x_w; (void)v3950;
const BV v3951=bt("print"); (void)v3951;
const BV v3952=bb(b_cmp(v3950,v3951)==0); (void)v3952;
if(v3952.i){
const BV v3953=bt("io"); (void)v3953;
return v3953;
}
const BV v3954=x_w; (void)v3954;
const BV v3955=bt("channel"); (void)v3955;
const BV v3956=bb(b_cmp(v3954,v3955)==0); (void)v3956;
if(v3956.i){
const BV v3957=bt("concurrency"); (void)v3957;
return v3957;
}
const BV v3958=x_w; (void)v3958;
const BV v3959=bt("send"); (void)v3959;
const BV v3960=bb(b_cmp(v3958,v3959)==0); (void)v3960;
if(v3960.i){
const BV v3961=bt("concurrency"); (void)v3961;
return v3961;
}
const BV v3962=x_w; (void)v3962;
const BV v3963=bt("recv"); (void)v3963;
const BV v3964=bb(b_cmp(v3962,v3963)==0); (void)v3964;
if(v3964.i){
const BV v3965=bt("concurrency"); (void)v3965;
return v3965;
}
const BV v3966=x_w; (void)v3966;
const BV v3967=bt("recv_cancel"); (void)v3967;
const BV v3968=bb(b_cmp(v3966,v3967)==0); (void)v3968;
if(v3968.i){
const BV v3969=bt("concurrency"); (void)v3969;
return v3969;
}
const BV v3970=x_w; (void)v3970;
const BV v3971=bt("select"); (void)v3971;
const BV v3972=bb(b_cmp(v3970,v3971)==0); (void)v3972;
if(v3972.i){
const BV v3973=bt("concurrency"); (void)v3973;
return v3973;
}
const BV v3974=x_w; (void)v3974;
const BV v3975=bt("close"); (void)v3975;
const BV v3976=bb(b_cmp(v3974,v3975)==0); (void)v3976;
if(v3976.i){
const BV v3977=bt("concurrency"); (void)v3977;
return v3977;
}
const BV v3978=x_w; (void)v3978;
const BV v3979=bt("lock"); (void)v3979;
const BV v3980=bb(b_cmp(v3978,v3979)==0); (void)v3980;
if(v3980.i){
const BV v3981=bt("concurrency"); (void)v3981;
return v3981;
}
const BV v3982=x_w; (void)v3982;
const BV v3983=bt("unlock"); (void)v3983;
const BV v3984=bb(b_cmp(v3982,v3983)==0); (void)v3984;
if(v3984.i){
const BV v3985=bt("concurrency"); (void)v3985;
return v3985;
}
const BV v3986=x_w; (void)v3986;
const BV v3987=bt("mutex_get"); (void)v3987;
const BV v3988=bb(b_cmp(v3986,v3987)==0); (void)v3988;
if(v3988.i){
const BV v3989=bt("concurrency"); (void)v3989;
return v3989;
}
const BV v3990=x_w; (void)v3990;
const BV v3991=bt("mutex_set"); (void)v3991;
const BV v3992=bb(b_cmp(v3990,v3991)==0); (void)v3992;
if(v3992.i){
const BV v3993=bt("concurrency"); (void)v3993;
return v3993;
}
const BV v3994=x_w; (void)v3994;
const BV v3995=bt("atomic"); (void)v3995;
const BV v3996=bb(b_cmp(v3994,v3995)==0); (void)v3996;
if(v3996.i){
const BV v3997=bt("concurrency"); (void)v3997;
return v3997;
}
const BV v3998=x_w; (void)v3998;
const BV v3999=bt("atomic_load"); (void)v3999;
const BV v4000=bb(b_cmp(v3998,v3999)==0); (void)v4000;
if(v4000.i){
const BV v4001=bt("concurrency"); (void)v4001;
return v4001;
}
const BV v4002=x_w; (void)v4002;
const BV v4003=bt("atomic_store"); (void)v4003;
const BV v4004=bb(b_cmp(v4002,v4003)==0); (void)v4004;
if(v4004.i){
const BV v4005=bt("concurrency"); (void)v4005;
return v4005;
}
const BV v4006=x_w; (void)v4006;
const BV v4007=bt("atomic_add"); (void)v4007;
const BV v4008=bb(b_cmp(v4006,v4007)==0); (void)v4008;
if(v4008.i){
const BV v4009=bt("concurrency"); (void)v4009;
return v4009;
}
const BV v4010=x_w; (void)v4010;
const BV v4011=bt("cancel_token"); (void)v4011;
const BV v4012=bb(b_cmp(v4010,v4011)==0); (void)v4012;
if(v4012.i){
const BV v4013=bt("concurrency"); (void)v4013;
return v4013;
}
const BV v4014=x_w; (void)v4014;
const BV v4015=bt("cancel"); (void)v4015;
const BV v4016=bb(b_cmp(v4014,v4015)==0); (void)v4016;
if(v4016.i){
const BV v4017=bt("concurrency"); (void)v4017;
return v4017;
}
const BV v4018=x_w; (void)v4018;
const BV v4019=bt("is_cancelled"); (void)v4019;
const BV v4020=bb(b_cmp(v4018,v4019)==0); (void)v4020;
if(v4020.i){
const BV v4021=bt("concurrency"); (void)v4021;
return v4021;
}
const BV v4022=x_w; (void)v4022;
const BV v4023=bt("read_file"); (void)v4023;
const BV v4024=bb(b_cmp(v4022,v4023)==0); (void)v4024;
if(v4024.i){
const BV v4025=bt("io"); (void)v4025;
return v4025;
}
const BV v4026=x_w; (void)v4026;
const BV v4027=bt("write_file"); (void)v4027;
const BV v4028=bb(b_cmp(v4026,v4027)==0); (void)v4028;
if(v4028.i){
const BV v4029=bt("io"); (void)v4029;
return v4029;
}
const BV v4030=bt(""); (void)v4030;
return v4030;
return bi(0);}
BV f_indexTree(BV x_tree){
(void)x_tree;
const BV v4031=b_map(); (void)v4031;
const BV v4032=b_num("0"); (void)v4032;
const BV v4033=bt("~"); (void)v4033;
b_put(v4031,v4032,v4033);
BV x_words=v4031; (void)x_words;
const BV v4034=b_map(); (void)v4034;
const BV v4035=b_num("0"); (void)v4035;
const BV v4036=b_num("0"); (void)v4036;
b_put(v4034,v4035,v4036);
BV x_jump=v4034; (void)x_jump;
const BV v4037=b_map(); (void)v4037;
const BV v4038=b_num("0"); (void)v4038;
const BV v4039=b_num("0"); (void)v4039;
b_put(v4037,v4038,v4039);
BV x_stack=v4037; (void)x_stack;
const BV v4040=x_tree; (void)v4040;
const BV v4041=b_bytes_from_text(v4040); (void)v4041;
BV x_data=v4041; (void)x_data;
const BV v4042=x_data; (void)v4042;
const BV v4043=b_bytes_len(v4042); (void)v4043;
BV x_size=v4043; (void)x_size;
const BV v4044=b_num("0"); (void)v4044;
BV x_depth=v4044; (void)x_depth;
const BV v4045=b_num("0"); (void)v4045;
BV x_id=v4045; (void)x_id;
const BV v4046=b_num("0"); (void)v4046;
BV x_i=v4046; (void)x_i;
for(;;){
const BV v4047=x_i; (void)v4047;
const BV v4048=x_size; (void)v4048;
const BV v4049=bb(b_cmp(v4047,v4048)<0); (void)v4049;
if(!v4049.i)break;
const BV v4050=x_data; (void)v4050;
const BV v4051=x_i; (void)v4051;
const BV v4052=b_bytes_at(v4050, v4051); (void)v4052;
BV x_b=v4052; (void)x_b;
const BV v4053=x_b; (void)v4053;
const BV v4054=b_num("32"); (void)v4054;
const BV v4055=bb(b_cmp(v4053,v4054)==0); (void)v4055;
if(v4055.i){
const BV v4056=x_i; (void)v4056;
const BV v4057=b_num("1"); (void)v4057;
const BV v4058=bi((int32_t)((uint32_t)v4056.i+(uint32_t)v4057.i)); (void)v4058;
x_i=v4058;
continue;
}
const BV v4059=x_i; (void)v4059;
BV x_start=v4059; (void)x_start;
const BV v4060=x_id; (void)v4060;
const BV v4061=b_num("1"); (void)v4061;
const BV v4062=bi((int32_t)((uint32_t)v4060.i+(uint32_t)v4061.i)); (void)v4062;
x_id=v4062;
const BV v4063=x_i; (void)v4063;
const BV v4064=b_num("1"); (void)v4064;
const BV v4065=bi((int32_t)((uint32_t)v4063.i+(uint32_t)v4064.i)); (void)v4065;
x_i=v4065;
const BV v4066=x_b; (void)v4066;
const BV v4067=b_num("40"); (void)v4067;
const BV v4068=bb(b_cmp(v4066,v4067)==0); (void)v4068;
if(v4068.i){
const BV v4069=x_depth; (void)v4069;
const BV v4070=b_num("1"); (void)v4070;
const BV v4071=bi((int32_t)((uint32_t)v4069.i+(uint32_t)v4070.i)); (void)v4071;
x_depth=v4071;
const BV v4072=x_stack; (void)v4072;
const BV v4073=x_depth; (void)v4073;
const BV v4074=x_id; (void)v4074;
b_put(v4072,v4073,v4074);
}else{
const BV v4075=x_b; (void)v4075;
const BV v4076=b_num("41"); (void)v4076;
const BV v4077=bb(b_cmp(v4075,v4076)==0); (void)v4077;
if(v4077.i){
const BV v4078=x_jump; (void)v4078;
const BV v4079=x_stack; (void)v4079;
const BV v4080=x_depth; (void)v4080;
const BV v4081=b_at(v4079,v4080); (void)v4081;
const BV v4082=x_id; (void)v4082;
const BV v4083=b_num("1"); (void)v4083;
const BV v4084=bi((int32_t)((uint32_t)v4082.i+(uint32_t)v4083.i)); (void)v4084;
b_put(v4078,v4081,v4084);
const BV v4085=x_depth; (void)v4085;
const BV v4086=b_num("1"); (void)v4086;
const BV v4087=bi((int32_t)((uint32_t)v4085.i-(uint32_t)v4086.i)); (void)v4087;
x_depth=v4087;
}else{
const BV v4088=x_b; (void)v4088;
const BV v4089=b_num("34"); (void)v4089;
const BV v4090=bb(b_cmp(v4088,v4089)==0); (void)v4090;
BV v4091=v4090;
if(!v4090.i){
const BV v4092=x_b; (void)v4092;
const BV v4093=b_num("39"); (void)v4093;
const BV v4094=bb(b_cmp(v4092,v4093)==0); (void)v4094;
v4091=v4094;}
const BV v4095=v4091; (void)v4095;
if(v4095.i){
for(;;){
const BV v4096=x_i; (void)v4096;
const BV v4097=x_size; (void)v4097;
const BV v4098=bb(b_cmp(v4096,v4097)<0); (void)v4098;
if(!v4098.i)break;
const BV v4099=x_data; (void)v4099;
const BV v4100=x_i; (void)v4100;
const BV v4101=b_bytes_at(v4099, v4100); (void)v4101;
BV x_ch=v4101; (void)x_ch;
const BV v4102=x_i; (void)v4102;
const BV v4103=b_num("1"); (void)v4103;
const BV v4104=bi((int32_t)((uint32_t)v4102.i+(uint32_t)v4103.i)); (void)v4104;
x_i=v4104;
const BV v4105=x_ch; (void)v4105;
const BV v4106=x_b; (void)v4106;
const BV v4107=bb(b_cmp(v4105,v4106)==0); (void)v4107;
if(v4107.i){
break;
}
const BV v4108=x_ch; (void)v4108;
const BV v4109=b_num("92"); (void)v4109;
const BV v4110=bb(b_cmp(v4108,v4109)==0); (void)v4110;
if(v4110.i){
const BV v4111=x_i; (void)v4111;
const BV v4112=b_num("1"); (void)v4112;
const BV v4113=bi((int32_t)((uint32_t)v4111.i+(uint32_t)v4112.i)); (void)v4113;
x_i=v4113;
}
}
}else{
for(;;){
const BV v4114=x_i; (void)v4114;
const BV v4115=x_size; (void)v4115;
const BV v4116=bb(b_cmp(v4114,v4115)<0); (void)v4116;
if(!v4116.i)break;
const BV v4117=x_data; (void)v4117;
const BV v4118=x_i; (void)v4118;
const BV v4119=b_bytes_at(v4117, v4118); (void)v4119;
BV x_ch=v4119; (void)x_ch;
const BV v4120=x_ch; (void)v4120;
const BV v4121=b_num("32"); (void)v4121;
const BV v4122=bb(b_cmp(v4120,v4121)==0); (void)v4122;
BV v4123=v4122;
if(!v4122.i){
const BV v4124=x_ch; (void)v4124;
const BV v4125=b_num("40"); (void)v4125;
const BV v4126=bb(b_cmp(v4124,v4125)==0); (void)v4126;
v4123=v4126;}
const BV v4127=v4123; (void)v4127;
BV v4128=v4127;
if(!v4127.i){
const BV v4129=x_ch; (void)v4129;
const BV v4130=b_num("41"); (void)v4130;
const BV v4131=bb(b_cmp(v4129,v4130)==0); (void)v4131;
v4128=v4131;}
const BV v4132=v4128; (void)v4132;
if(v4132.i){
break;
}
const BV v4133=x_i; (void)v4133;
const BV v4134=b_num("1"); (void)v4134;
const BV v4135=bi((int32_t)((uint32_t)v4133.i+(uint32_t)v4134.i)); (void)v4135;
x_i=v4135;
}
}
}
}
const BV v4136=x_words; (void)v4136;
const BV v4137=x_id; (void)v4137;
const BV v4138=x_tree; (void)v4138;
const BV v4139=x_start; (void)v4139;
const BV v4140=x_i; (void)v4140;
const BV v4141=b_text_slice(v4138, v4139, v4140); (void)v4141;
b_put(v4136,v4137,v4141);
const BV v4142=x_jump; (void)v4142;
const BV v4143=x_id; (void)v4143;
const BV v4144=x_id; (void)v4144;
const BV v4145=b_num("1"); (void)v4145;
const BV v4146=bi((int32_t)((uint32_t)v4144.i+(uint32_t)v4145.i)); (void)v4146;
b_put(v4142,v4143,v4146);
}
const BV v4147=x_words; (void)v4147;
const BV v4148=x_id; (void)v4148;
const BV v4149=b_num("1"); (void)v4149;
const BV v4150=bi((int32_t)((uint32_t)v4148.i+(uint32_t)v4149.i)); (void)v4150;
const BV v4151=bt(")"); (void)v4151;
b_put(v4147,v4150,v4151);
BV v4152=b_group(B_RECORD,10);
const BV v4153=x_words; (void)v4153;
v4152.items[0]=v4153;
const BV v4154=x_jump; (void)v4154;
v4152.items[1]=v4154;
const BV v4155=b_map(); (void)v4155;
const BV v4156=bt(""); (void)v4156;
const BV v4157=b_num("0"); (void)v4157;
b_put(v4155,v4156,v4157);
v4152.items[2]=v4155;
const BV v4158=b_map(); (void)v4158;
const BV v4159=bt("!"); (void)v4159;
const BV v4160=bt(""); (void)v4160;
b_put(v4158,v4159,v4160);
v4152.items[3]=v4158;
const BV v4161=b_num("0"); (void)v4161;
v4152.items[4]=v4161;
const BV v4162=bt("Unit"); (void)v4162;
v4152.items[5]=v4162;
const BV v4163=b_num("0"); (void)v4163;
v4152.items[6]=v4163;
const BV v4164=b_num("0"); (void)v4164;
v4152.items[7]=v4164;
const BV v4165=bb(0); (void)v4165;
v4152.items[8]=v4165;
const BV v4166=b_num("0"); (void)v4166;
v4152.items[9]=v4166;
const BV v4167=v4152; (void)v4167;
return v4167;
return bi(0);}
BV f_sibling(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v4168=x_n; (void)v4168;
const BV v4169=b_num("0"); (void)v4169;
const BV v4170=bb(b_cmp(v4168,v4169)==0); (void)v4170;
if(v4170.i){
const BV v4171=b_num("0"); (void)v4171;
return v4171;
}
const BV v4172=x_c; (void)v4172;
const BV v4173=b_field(v4172,1); (void)v4173;
const BV v4174=x_n; (void)v4174;
const BV v4175=b_at(v4173,v4174); (void)v4175;
BV x_k=v4175; (void)x_k;
const BV v4176=x_c; (void)v4176;
const BV v4177=b_field(v4176,0); (void)v4177;
const BV v4178=x_k; (void)v4178;
const BV v4179=b_at(v4177,v4178); (void)v4179;
const BV v4180=bt(")"); (void)v4180;
const BV v4181=bb(b_cmp(v4179,v4180)==0); (void)v4181;
if(v4181.i){
const BV v4182=b_num("0"); (void)v4182;
return v4182;
}
const BV v4183=x_k; (void)v4183;
return v4183;
return bi(0);}
BV f_child(BV x_c, BV x_n, BV x_index){
(void)x_c;
(void)x_n;
(void)x_index;
const BV v4184=x_c; (void)v4184;
const BV v4185=b_field(v4184,0); (void)v4185;
const BV v4186=x_n; (void)v4186;
const BV v4187=b_at(v4185,v4186); (void)v4187;
const BV v4188=bt("("); (void)v4188;
const BV v4189=bb(b_cmp(v4187,v4188)!=0); (void)v4189;
if(v4189.i){
const BV v4190=b_num("0"); (void)v4190;
return v4190;
}
const BV v4191=x_n; (void)v4191;
const BV v4192=b_num("1"); (void)v4192;
const BV v4193=bi((int32_t)((uint32_t)v4191.i+(uint32_t)v4192.i)); (void)v4193;
BV x_k=v4193; (void)x_k;
const BV v4194=x_c; (void)v4194;
const BV v4195=b_field(v4194,0); (void)v4195;
const BV v4196=x_k; (void)v4196;
const BV v4197=b_at(v4195,v4196); (void)v4197;
const BV v4198=bt(")"); (void)v4198;
const BV v4199=bb(b_cmp(v4197,v4198)==0); (void)v4199;
if(v4199.i){
const BV v4200=b_num("0"); (void)v4200;
return v4200;
}
const BV v4202=b_num("0"); (void)v4202;
const BV v4203=x_index; (void)v4203;
for(int v4201=v4202.i;v4201<v4203.i;v4201++){
BV x_i=bi(v4201); (void)x_i;
const BV v4204=x_c; (void)v4204;
const BV v4205=x_k; (void)v4205;
const BV v4206=f_sibling(v4204, v4205); (void)v4206;
x_k=v4206;
const BV v4207=x_k; (void)v4207;
const BV v4208=b_num("0"); (void)v4208;
const BV v4209=bb(b_cmp(v4207,v4208)==0); (void)v4209;
if(v4209.i){
break;
}
}
const BV v4210=x_k; (void)v4210;
return v4210;
return bi(0);}
BV f_atom(BV x_c, BV x_n, BV x_index){
(void)x_c;
(void)x_n;
(void)x_index;
const BV v4211=x_c; (void)v4211;
const BV v4212=b_field(v4211,0); (void)v4212;
const BV v4213=x_c; (void)v4213;
const BV v4214=x_n; (void)v4214;
const BV v4215=x_index; (void)v4215;
const BV v4216=f_child(v4213, v4214, v4215); (void)v4216;
const BV v4217=b_at(v4212,v4216); (void)v4217;
return v4217;
return bi(0);}
BV f_tag(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v4218=x_c; (void)v4218;
const BV v4219=x_n; (void)v4219;
const BV v4220=b_num("0"); (void)v4220;
const BV v4221=f_atom(v4218, v4219, v4220); (void)v4221;
return v4221;
return bi(0);}
BV f_arity(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v4222=x_c; (void)v4222;
const BV v4223=x_n; (void)v4223;
const BV v4224=b_num("0"); (void)v4224;
const BV v4225=f_child(v4222, v4223, v4224); (void)v4225;
BV x_k=v4225; (void)x_k;
const BV v4226=b_num("0"); (void)v4226;
BV x_count=v4226; (void)x_count;
for(;;){
const BV v4227=x_k; (void)v4227;
const BV v4228=b_num("0"); (void)v4228;
const BV v4229=bb(b_cmp(v4227,v4228)!=0); (void)v4229;
if(!v4229.i)break;
const BV v4230=x_count; (void)v4230;
const BV v4231=b_num("1"); (void)v4231;
const BV v4232=bi((int32_t)((uint32_t)v4230.i+(uint32_t)v4231.i)); (void)v4232;
x_count=v4232;
const BV v4233=x_c; (void)v4233;
const BV v4234=x_k; (void)v4234;
const BV v4235=f_sibling(v4233, v4234); (void)v4235;
x_k=v4235;
}
const BV v4236=x_count; (void)v4236;
return v4236;
return bi(0);}
BV f_position(BV x_c, BV x_n, BV x_w){
(void)x_c;
(void)x_n;
(void)x_w;
const BV v4237=x_c; (void)v4237;
const BV v4238=x_n; (void)v4238;
const BV v4239=b_num("0"); (void)v4239;
const BV v4240=f_child(v4237, v4238, v4239); (void)v4240;
BV x_k=v4240; (void)x_k;
const BV v4241=b_num("0"); (void)v4241;
BV x_i=v4241; (void)x_i;
for(;;){
const BV v4242=x_k; (void)v4242;
const BV v4243=b_num("0"); (void)v4243;
const BV v4244=bb(b_cmp(v4242,v4243)!=0); (void)v4244;
if(!v4244.i)break;
const BV v4245=x_c; (void)v4245;
const BV v4246=b_field(v4245,0); (void)v4246;
const BV v4247=x_k; (void)v4247;
const BV v4248=b_at(v4246,v4247); (void)v4248;
const BV v4249=x_w; (void)v4249;
const BV v4250=bb(b_cmp(v4248,v4249)==0); (void)v4250;
if(v4250.i){
const BV v4251=x_i; (void)v4251;
return v4251;
}
const BV v4252=x_i; (void)v4252;
const BV v4253=b_num("1"); (void)v4253;
const BV v4254=bi((int32_t)((uint32_t)v4252.i+(uint32_t)v4253.i)); (void)v4254;
x_i=v4254;
const BV v4255=x_c; (void)v4255;
const BV v4256=x_k; (void)v4256;
const BV v4257=f_sibling(v4255, v4256); (void)v4257;
x_k=v4257;
}
const BV v4258=b_num("1"); (void)v4258;
const BV v4259=bi((int32_t)(0u-(uint32_t)v4258.i)); (void)v4259;
return v4259;
return bi(0);}
BV f_findItem(BV x_c, BV x_n, BV x_w){
(void)x_c;
(void)x_n;
(void)x_w;
const BV v4260=x_c; (void)v4260;
const BV v4261=x_n; (void)v4261;
const BV v4262=b_num("0"); (void)v4262;
const BV v4263=f_child(v4260, v4261, v4262); (void)v4263;
BV x_k=v4263; (void)x_k;
for(;;){
const BV v4264=x_k; (void)v4264;
const BV v4265=b_num("0"); (void)v4265;
const BV v4266=bb(b_cmp(v4264,v4265)!=0); (void)v4266;
if(!v4266.i)break;
const BV v4267=x_c; (void)v4267;
const BV v4268=x_k; (void)v4268;
const BV v4269=b_num("1"); (void)v4269;
const BV v4270=f_atom(v4267, v4268, v4269); (void)v4270;
const BV v4271=x_w; (void)v4271;
const BV v4272=bb(b_cmp(v4270,v4271)==0); (void)v4272;
if(v4272.i){
const BV v4273=x_k; (void)v4273;
return v4273;
}
const BV v4274=x_c; (void)v4274;
const BV v4275=x_k; (void)v4275;
const BV v4276=f_sibling(v4274, v4275); (void)v4276;
x_k=v4276;
}
const BV v4277=b_num("0"); (void)v4277;
return v4277;
return bi(0);}
BV f_fact(BV x_c, BV x_key){
(void)x_c;
(void)x_key;
const BV v4278=x_c; (void)v4278;
const BV v4279=b_field(v4278,3); (void)v4279;
const BV v4280=x_key; (void)v4280;
const BV v4281=b_map_contains(v4279, v4280); (void)v4281;
if(v4281.i){
const BV v4282=x_c; (void)v4282;
const BV v4283=b_field(v4282,3); (void)v4283;
const BV v4284=x_key; (void)v4284;
const BV v4285=b_at(v4283,v4284); (void)v4285;
return v4285;
}
const BV v4286=bt(""); (void)v4286;
return v4286;
return bi(0);}
BV f_save(BV x_c, BV x_key, BV x_value){
(void)x_c;
(void)x_key;
(void)x_value;
const BV v4287=x_c; (void)v4287;
const BV v4288=b_field(v4287,3); (void)v4288;
BV x_table=v4288; (void)x_table;
const BV v4289=x_table; (void)v4289;
const BV v4290=x_key; (void)v4290;
const BV v4291=x_value; (void)v4291;
b_put(v4289,v4290,v4291);
return bi(0);}
BV f_number(BV x_c, BV x_key){
(void)x_c;
(void)x_key;
const BV v4292=x_c; (void)v4292;
const BV v4293=b_field(v4292,2); (void)v4293;
const BV v4294=x_key; (void)v4294;
const BV v4295=b_map_contains(v4293, v4294); (void)v4295;
if(v4295.i){
const BV v4296=x_c; (void)v4296;
const BV v4297=b_field(v4296,2); (void)v4297;
const BV v4298=x_key; (void)v4298;
const BV v4299=b_at(v4297,v4298); (void)v4299;
return v4299;
}
const BV v4300=b_num("0"); (void)v4300;
return v4300;
return bi(0);}
BV f_mark(BV x_c, BV x_key, BV x_n){
(void)x_c;
(void)x_key;
(void)x_n;
const BV v4301=x_c; (void)v4301;
const BV v4302=b_field(v4301,2); (void)v4302;
BV x_table=v4302; (void)x_table;
const BV v4303=x_table; (void)v4303;
const BV v4304=x_key; (void)v4304;
const BV v4305=x_n; (void)v4305;
b_put(v4303,v4304,v4305);
return bi(0);}
BV f_reject(BV x_c, BV x_message){
(void)x_c;
(void)x_message;
const BV v4306=x_c; (void)v4306;
const BV v4307=b_field(v4306,3); (void)v4307;
const BV v4308=bt("!"); (void)v4308;
const BV v4309=b_at(v4307,v4308); (void)v4309;
const BV v4310=bt(""); (void)v4310;
const BV v4311=bb(b_cmp(v4309,v4310)==0); (void)v4311;
if(v4311.i){
const BV v4312=x_c; (void)v4312;
const BV v4313=bt("!"); (void)v4313;
const BV v4314=x_message; (void)v4314;
const BV v4315=f_save(v4312, v4313, v4314); (void)v4315;
}
const BV v4316=bt("Any"); (void)v4316;
return v4316;
return bi(0);}
BV f_enter(BV x_c, BV x_id){
(void)x_c;
(void)x_id;
const BV v4317=x_c; (void)v4317;
BV x_inner=v4317; (void)x_inner;
const BV v4318=x_c; (void)v4318;
const BV v4319=bt("parent"); (void)v4319;
const BV v4320=x_id; (void)v4320;
const BV v4321=b_int_to_text(v4320); (void)v4321;
const BV v4322=b_concat(v4319,v4321); (void)v4322;
const BV v4323=x_c; (void)v4323;
const BV v4324=b_field(v4323,4); (void)v4324;
const BV v4325=f_mark(v4318, v4322, v4324); (void)v4325;
const BV v4326=x_id; (void)v4326;
x_inner=b_with(x_inner,4,v4326);
const BV v4327=x_inner; (void)v4327;
return v4327;
return bi(0);}
BV f_localKey(BV x_scope, BV x_name){
(void)x_scope;
(void)x_name;
const BV v4328=x_scope; (void)v4328;
const BV v4329=b_int_to_text(v4328); (void)v4329;
const BV v4330=bt(":"); (void)v4330;
const BV v4331=b_concat(v4329,v4330); (void)v4331;
const BV v4332=x_name; (void)v4332;
const BV v4333=b_concat(v4331,v4332); (void)v4333;
return v4333;
return bi(0);}
BV f_lookup(BV x_c, BV x_name){
(void)x_c;
(void)x_name;
const BV v4334=x_c; (void)v4334;
const BV v4335=b_field(v4334,4); (void)v4335;
BV x_id=v4335; (void)x_id;
for(;;){
const BV v4336=x_id; (void)v4336;
const BV v4337=b_num("0"); (void)v4337;
const BV v4338=bb(b_cmp(v4336,v4337)!=0); (void)v4338;
if(!v4338.i)break;
const BV v4339=x_id; (void)v4339;
const BV v4340=x_name; (void)v4340;
const BV v4341=f_localKey(v4339, v4340); (void)v4341;
BV x_key=v4341; (void)x_key;
const BV v4342=x_c; (void)v4342;
const BV v4343=b_field(v4342,3); (void)v4343;
const BV v4344=x_key; (void)v4344;
const BV v4345=b_map_contains(v4343, v4344); (void)v4345;
if(v4345.i){
const BV v4346=x_key; (void)v4346;
return v4346;
}
const BV v4347=x_c; (void)v4347;
const BV v4348=bt("parent"); (void)v4348;
const BV v4349=x_id; (void)v4349;
const BV v4350=b_int_to_text(v4349); (void)v4350;
const BV v4351=b_concat(v4348,v4350); (void)v4351;
const BV v4352=f_number(v4347, v4351); (void)v4352;
x_id=v4352;
}
const BV v4353=x_c; (void)v4353;
const BV v4354=bt("py:"); (void)v4354;
const BV v4355=x_name; (void)v4355;
const BV v4356=b_concat(v4354,v4355); (void)v4356;
const BV v4357=f_number(v4353, v4356); (void)v4357;
const BV v4358=b_num("0"); (void)v4358;
const BV v4359=bb(b_cmp(v4357,v4358)!=0); (void)v4359;
if(v4359.i){
const BV v4360=bt("py:"); (void)v4360;
const BV v4361=x_name; (void)v4361;
const BV v4362=b_concat(v4360,v4361); (void)v4362;
return v4362;
}
const BV v4363=bt(""); (void)v4363;
return v4363;
return bi(0);}
BV f_bind(BV x_c, BV x_name, BV x_ty, BV x_writable){
(void)x_c;
(void)x_name;
(void)x_ty;
(void)x_writable;
const BV v4364=x_c; (void)v4364;
const BV v4365=b_field(v4364,4); (void)v4365;
const BV v4366=x_name; (void)v4366;
const BV v4367=f_localKey(v4365, v4366); (void)v4367;
BV x_key=v4367; (void)x_key;
const BV v4368=x_c; (void)v4368;
const BV v4369=x_key; (void)v4369;
const BV v4370=x_ty; (void)v4370;
const BV v4371=f_save(v4368, v4369, v4370); (void)v4371;
const BV v4372=x_writable; (void)v4372;
if(v4372.i){
const BV v4373=x_c; (void)v4373;
const BV v4374=bt("var"); (void)v4374;
const BV v4375=x_key; (void)v4375;
const BV v4376=b_concat(v4374,v4375); (void)v4376;
const BV v4377=b_num("1"); (void)v4377;
const BV v4378=f_mark(v4373, v4376, v4377); (void)v4378;
}
return bi(0);}
BV f_baseType(BV x_t){
(void)x_t;
const BV v4380=b_num("0"); (void)v4380;
const BV v4381=x_t; (void)v4381;
const BV v4382=b_text_len(v4381); (void)v4382;
for(int v4379=v4380.i;v4379<v4382.i;v4379++){
BV x_i=bi(v4379); (void)x_i;
const BV v4383=x_t; (void)v4383;
const BV v4384=x_i; (void)v4384;
const BV v4385=b_text_byte_at(v4383, v4384); (void)v4385;
const BV v4386=b_num("60"); (void)v4386;
const BV v4387=bb(b_cmp(v4385,v4386)==0); (void)v4387;
if(v4387.i){
const BV v4388=x_t; (void)v4388;
const BV v4389=b_num("0"); (void)v4389;
const BV v4390=x_i; (void)v4390;
const BV v4391=b_text_slice(v4388, v4389, v4390); (void)v4391;
return v4391;
}
}
const BV v4392=x_t; (void)v4392;
return v4392;
return bi(0);}
BV f_typeArg(BV x_t, BV x_index){
(void)x_t;
(void)x_index;
const BV v4393=b_num("0"); (void)v4393;
BV x_level=v4393; (void)x_level;
const BV v4394=b_num("0"); (void)v4394;
BV x_start=v4394; (void)x_start;
const BV v4395=b_num("0"); (void)v4395;
BV x_k=v4395; (void)x_k;
const BV v4397=b_num("0"); (void)v4397;
const BV v4398=x_t; (void)v4398;
const BV v4399=b_text_len(v4398); (void)v4399;
for(int v4396=v4397.i;v4396<v4399.i;v4396++){
BV x_i=bi(v4396); (void)x_i;
const BV v4400=x_t; (void)v4400;
const BV v4401=x_i; (void)v4401;
const BV v4402=b_text_byte_at(v4400, v4401); (void)v4402;
BV x_b=v4402; (void)x_b;
const BV v4403=x_b; (void)v4403;
const BV v4404=b_num("60"); (void)v4404;
const BV v4405=bb(b_cmp(v4403,v4404)==0); (void)v4405;
if(v4405.i){
const BV v4406=x_level; (void)v4406;
const BV v4407=b_num("0"); (void)v4407;
const BV v4408=bb(b_cmp(v4406,v4407)==0); (void)v4408;
if(v4408.i){
const BV v4409=x_i; (void)v4409;
const BV v4410=b_num("1"); (void)v4410;
const BV v4411=bi((int32_t)((uint32_t)v4409.i+(uint32_t)v4410.i)); (void)v4411;
x_start=v4411;
}
const BV v4412=x_level; (void)v4412;
const BV v4413=b_num("1"); (void)v4413;
const BV v4414=bi((int32_t)((uint32_t)v4412.i+(uint32_t)v4413.i)); (void)v4414;
x_level=v4414;
}else{
const BV v4415=x_level; (void)v4415;
const BV v4416=b_num("1"); (void)v4416;
const BV v4417=bb(b_cmp(v4415,v4416)==0); (void)v4417;
BV v4418=v4417;
if(v4417.i){
const BV v4419=x_b; (void)v4419;
const BV v4420=b_num("44"); (void)v4420;
const BV v4421=bb(b_cmp(v4419,v4420)==0); (void)v4421;
BV v4422=v4421;
if(!v4421.i){
const BV v4423=x_b; (void)v4423;
const BV v4424=b_num("62"); (void)v4424;
const BV v4425=bb(b_cmp(v4423,v4424)==0); (void)v4425;
v4422=v4425;}
const BV v4426=v4422; (void)v4426;
v4418=v4426;}
const BV v4427=v4418; (void)v4427;
if(v4427.i){
const BV v4428=x_index; (void)v4428;
const BV v4429=x_k; (void)v4429;
const BV v4430=bb(b_cmp(v4428,v4429)==0); (void)v4430;
if(v4430.i){
const BV v4431=x_t; (void)v4431;
const BV v4432=x_start; (void)v4432;
const BV v4433=x_i; (void)v4433;
const BV v4434=b_text_slice(v4431, v4432, v4433); (void)v4434;
return v4434;
}
const BV v4435=x_b; (void)v4435;
const BV v4436=b_num("62"); (void)v4436;
const BV v4437=bb(b_cmp(v4435,v4436)==0); (void)v4437;
if(v4437.i){
break;
}
const BV v4438=x_i; (void)v4438;
const BV v4439=b_num("2"); (void)v4439;
const BV v4440=bi((int32_t)((uint32_t)v4438.i+(uint32_t)v4439.i)); (void)v4440;
x_start=v4440;
const BV v4441=x_k; (void)v4441;
const BV v4442=b_num("1"); (void)v4442;
const BV v4443=bi((int32_t)((uint32_t)v4441.i+(uint32_t)v4442.i)); (void)v4443;
x_k=v4443;
}else{
const BV v4444=x_b; (void)v4444;
const BV v4445=b_num("62"); (void)v4445;
const BV v4446=bb(b_cmp(v4444,v4445)==0); (void)v4446;
if(v4446.i){
const BV v4447=x_level; (void)v4447;
const BV v4448=b_num("1"); (void)v4448;
const BV v4449=bi((int32_t)((uint32_t)v4447.i-(uint32_t)v4448.i)); (void)v4449;
x_level=v4449;
}
}
}
}
const BV v4450=bt(""); (void)v4450;
return v4450;
return bi(0);}
BV f_typeCount(BV x_t){
(void)x_t;
const BV v4451=b_num("0"); (void)v4451;
BV x_count=v4451; (void)x_count;
for(;;){
const BV v4452=x_t; (void)v4452;
const BV v4453=x_count; (void)v4453;
const BV v4454=f_typeArg(v4452, v4453); (void)v4454;
const BV v4455=bt(""); (void)v4455;
const BV v4456=bb(b_cmp(v4454,v4455)!=0); (void)v4456;
if(!v4456.i)break;
const BV v4457=x_count; (void)v4457;
const BV v4458=b_num("1"); (void)v4458;
const BV v4459=bi((int32_t)((uint32_t)v4457.i+(uint32_t)v4458.i)); (void)v4459;
x_count=v4459;
}
const BV v4460=x_count; (void)v4460;
return v4460;
return bi(0);}
BV f_appendType(BV x_body, BV x_value){
(void)x_body;
(void)x_value;
const BV v4461=x_body; (void)v4461;
const BV v4462=bt(""); (void)v4462;
const BV v4463=bb(b_cmp(v4461,v4462)==0); (void)v4463;
if(v4463.i){
const BV v4464=x_value; (void)v4464;
return v4464;
}
const BV v4465=x_body; (void)v4465;
const BV v4466=bt(", "); (void)v4466;
const BV v4467=b_concat(v4465,v4466); (void)v4467;
const BV v4468=x_value; (void)v4468;
const BV v4469=b_concat(v4467,v4468); (void)v4469;
return v4469;
return bi(0);}
BV f_applied(BV x_name, BV x_args){
(void)x_name;
(void)x_args;
const BV v4470=x_args; (void)v4470;
const BV v4471=bt(""); (void)v4471;
const BV v4472=bb(b_cmp(v4470,v4471)==0); (void)v4472;
if(v4472.i){
const BV v4473=x_name; (void)v4473;
return v4473;
}
const BV v4474=x_name; (void)v4474;
const BV v4475=bt("<"); (void)v4475;
const BV v4476=b_concat(v4474,v4475); (void)v4476;
const BV v4477=x_args; (void)v4477;
const BV v4478=b_concat(v4476,v4477); (void)v4478;
const BV v4479=bt(">"); (void)v4479;
const BV v4480=b_concat(v4478,v4479); (void)v4480;
return v4480;
return bi(0);}
BV f_syntaxType(BV x_c, BV x_node, BV x_trail){
(void)x_c;
(void)x_node;
(void)x_trail;
const BV v4481=x_node; (void)v4481;
const BV v4482=b_num("0"); (void)v4482;
const BV v4483=bb(b_cmp(v4481,v4482)==0); (void)v4483;
BV v4484=v4483;
if(!v4483.i){
const BV v4485=x_c; (void)v4485;
const BV v4486=b_field(v4485,0); (void)v4486;
const BV v4487=x_node; (void)v4487;
const BV v4488=b_at(v4486,v4487); (void)v4488;
const BV v4489=bt("~"); (void)v4489;
const BV v4490=bb(b_cmp(v4488,v4489)==0); (void)v4490;
v4484=v4490;}
const BV v4491=v4484; (void)v4491;
if(v4491.i){
const BV v4492=bt(""); (void)v4492;
return v4492;
}
const BV v4493=x_c; (void)v4493;
const BV v4494=x_node; (void)v4494;
const BV v4495=b_num("1"); (void)v4495;
const BV v4496=f_atom(v4493, v4494, v4495); (void)v4496;
BV x_name=v4496; (void)x_name;
const BV v4497=x_c; (void)v4497;
const BV v4498=bt("alias:"); (void)v4498;
const BV v4499=x_name; (void)v4499;
const BV v4500=b_concat(v4498,v4499); (void)v4500;
const BV v4501=f_number(v4497, v4500); (void)v4501;
BV x_alias=v4501; (void)x_alias;
const BV v4502=x_c; (void)v4502;
const BV v4503=x_c; (void)v4503;
const BV v4504=x_node; (void)v4504;
const BV v4505=b_num("2"); (void)v4505;
const BV v4506=f_child(v4503, v4504, v4505); (void)v4506;
const BV v4507=b_num("0"); (void)v4507;
const BV v4508=f_child(v4502, v4506, v4507); (void)v4508;
BV x_a=v4508; (void)x_a;
const BV v4509=x_alias; (void)v4509;
const BV v4510=b_num("0"); (void)v4510;
const BV v4511=bb(b_cmp(v4509,v4510)!=0); (void)v4511;
if(v4511.i){
const BV v4512=x_a; (void)v4512;
const BV v4513=b_num("0"); (void)v4513;
const BV v4514=bb(b_cmp(v4512,v4513)!=0); (void)v4514;
if(v4514.i){
const BV v4515=x_c; (void)v4515;
const BV v4516=bt("type alias "); (void)v4516;
const BV v4517=x_name; (void)v4517;
const BV v4518=b_concat(v4516,v4517); (void)v4518;
const BV v4519=bt(" does not accept type arguments"); (void)v4519;
const BV v4520=b_concat(v4518,v4519); (void)v4520;
const BV v4521=f_reject(v4515, v4520); (void)v4521;
return v4521;
}
const BV v4522=bt(" "); (void)v4522;
const BV v4523=x_trail; (void)v4523;
const BV v4524=b_concat(v4522,v4523); (void)v4524;
const BV v4525=bt(" "); (void)v4525;
const BV v4526=x_name; (void)v4526;
const BV v4527=b_concat(v4525,v4526); (void)v4527;
const BV v4528=bt(" "); (void)v4528;
const BV v4529=b_concat(v4527,v4528); (void)v4529;
const BV v4530=b_text_contains(v4524, v4529); (void)v4530;
if(v4530.i){
const BV v4531=x_c; (void)v4531;
const BV v4532=bt("cyclic type alias: "); (void)v4532;
const BV v4533=x_trail; (void)v4533;
const BV v4534=b_concat(v4532,v4533); (void)v4534;
const BV v4535=x_name; (void)v4535;
const BV v4536=b_concat(v4534,v4535); (void)v4536;
const BV v4537=f_reject(v4531, v4536); (void)v4537;
return v4537;
}
const BV v4538=x_c; (void)v4538;
const BV v4539=x_c; (void)v4539;
const BV v4540=x_alias; (void)v4540;
const BV v4541=b_num("2"); (void)v4541;
const BV v4542=f_child(v4539, v4540, v4541); (void)v4542;
const BV v4543=x_trail; (void)v4543;
const BV v4544=x_name; (void)v4544;
const BV v4545=b_concat(v4543,v4544); (void)v4545;
const BV v4546=bt(" -> "); (void)v4546;
const BV v4547=b_concat(v4545,v4546); (void)v4547;
const BV v4548=f_syntaxType(v4538, v4542, v4547); (void)v4548;
return v4548;
}
const BV v4549=bt(""); (void)v4549;
BV x_body=v4549; (void)x_body;
for(;;){
const BV v4550=x_a; (void)v4550;
const BV v4551=b_num("0"); (void)v4551;
const BV v4552=bb(b_cmp(v4550,v4551)!=0); (void)v4552;
if(!v4552.i)break;
const BV v4553=x_body; (void)v4553;
const BV v4554=x_c; (void)v4554;
const BV v4555=x_a; (void)v4555;
const BV v4556=x_trail; (void)v4556;
const BV v4557=f_syntaxType(v4554, v4555, v4556); (void)v4557;
const BV v4558=f_appendType(v4553, v4557); (void)v4558;
x_body=v4558;
const BV v4559=x_c; (void)v4559;
const BV v4560=x_a; (void)v4560;
const BV v4561=f_sibling(v4559, v4560); (void)v4561;
x_a=v4561;
}
const BV v4562=x_name; (void)v4562;
const BV v4563=x_body; (void)v4563;
const BV v4564=f_applied(v4562, v4563); (void)v4564;
return v4564;
return bi(0);}
BV f_typeAt(BV x_c, BV x_node, BV x_i){
(void)x_c;
(void)x_node;
(void)x_i;
const BV v4565=x_c; (void)v4565;
const BV v4566=x_c; (void)v4566;
const BV v4567=x_node; (void)v4567;
const BV v4568=x_i; (void)v4568;
const BV v4569=f_child(v4566, v4567, v4568); (void)v4569;
const BV v4570=bt(""); (void)v4570;
const BV v4571=f_syntaxType(v4565, v4569, v4570); (void)v4571;
return v4571;
return bi(0);}
BV f_compatible(BV x_want, BV x_got){
(void)x_want;
(void)x_got;
const BV v4572=x_want; (void)v4572;
const BV v4573=bt(""); (void)v4573;
const BV v4574=bb(b_cmp(v4572,v4573)==0); (void)v4574;
BV v4575=v4574;
if(!v4574.i){
const BV v4576=x_want; (void)v4576;
const BV v4577=x_got; (void)v4577;
const BV v4578=bb(b_cmp(v4576,v4577)==0); (void)v4578;
v4575=v4578;}
const BV v4579=v4575; (void)v4579;
BV v4580=v4579;
if(!v4579.i){
const BV v4581=x_want; (void)v4581;
const BV v4582=bt("Any"); (void)v4582;
const BV v4583=bb(b_cmp(v4581,v4582)==0); (void)v4583;
v4580=v4583;}
const BV v4584=v4580; (void)v4584;
BV v4585=v4584;
if(!v4584.i){
const BV v4586=x_got; (void)v4586;
const BV v4587=bt("Any"); (void)v4587;
const BV v4588=bb(b_cmp(v4586,v4587)==0); (void)v4588;
v4585=v4588;}
const BV v4589=v4585; (void)v4589;
if(v4589.i){
const BV v4590=bb(1); (void)v4590;
return v4590;
}
const BV v4591=x_want; (void)v4591;
const BV v4592=f_baseType(v4591); (void)v4592;
const BV v4593=bt("Ref"); (void)v4593;
const BV v4594=bb(b_cmp(v4592,v4593)==0); (void)v4594;
BV v4595=v4594;
if(v4594.i){
const BV v4596=x_got; (void)v4596;
const BV v4597=f_baseType(v4596); (void)v4597;
const BV v4598=bt("MutRef"); (void)v4598;
const BV v4599=bb(b_cmp(v4597,v4598)==0); (void)v4599;
v4595=v4599;}
const BV v4600=v4595; (void)v4600;
BV v4601=v4600;
if(v4600.i){
const BV v4602=x_want; (void)v4602;
const BV v4603=b_num("0"); (void)v4603;
const BV v4604=f_typeArg(v4602, v4603); (void)v4604;
const BV v4605=x_got; (void)v4605;
const BV v4606=b_num("0"); (void)v4606;
const BV v4607=f_typeArg(v4605, v4606); (void)v4607;
const BV v4608=bb(b_cmp(v4604,v4607)==0); (void)v4608;
v4601=v4608;}
const BV v4609=v4601; (void)v4609;
if(v4609.i){
const BV v4610=bb(1); (void)v4610;
return v4610;
}
const BV v4611=x_want; (void)v4611;
const BV v4612=f_baseType(v4611); (void)v4612;
const BV v4613=x_got; (void)v4613;
const BV v4614=f_baseType(v4613); (void)v4614;
const BV v4615=bb(b_cmp(v4612,v4614)!=0); (void)v4615;
if(v4615.i){
const BV v4616=bb(0); (void)v4616;
return v4616;
}
const BV v4618=b_num("0"); (void)v4618;
const BV v4619=x_want; (void)v4619;
const BV v4620=f_typeCount(v4619); (void)v4620;
for(int v4617=v4618.i;v4617<v4620.i;v4617++){
BV x_i=bi(v4617); (void)x_i;
const BV v4621=x_want; (void)v4621;
const BV v4622=x_i; (void)v4622;
const BV v4623=f_typeArg(v4621, v4622); (void)v4623;
const BV v4624=bt("Any"); (void)v4624;
const BV v4625=bb(b_cmp(v4623,v4624)==0); (void)v4625;
BV v4626=v4625;
if(!v4625.i){
const BV v4627=x_got; (void)v4627;
const BV v4628=x_i; (void)v4628;
const BV v4629=f_typeArg(v4627, v4628); (void)v4629;
const BV v4630=bt("Any"); (void)v4630;
const BV v4631=bb(b_cmp(v4629,v4630)==0); (void)v4631;
v4626=v4631;}
const BV v4632=v4626; (void)v4632;
if(v4632.i){
const BV v4633=bb(1); (void)v4633;
return v4633;
}
}
const BV v4634=bb(0); (void)v4634;
return v4634;
return bi(0);}
BV f_requireType(BV x_c, BV x_want, BV x_got){
(void)x_c;
(void)x_want;
(void)x_got;
const BV v4635=x_want; (void)v4635;
const BV v4636=x_got; (void)v4636;
const BV v4637=f_compatible(v4635, v4636); (void)v4637;
const BV v4638=bb(!v4637.i); (void)v4638;
if(v4638.i){
const BV v4639=x_c; (void)v4639;
const BV v4640=bt("expected "); (void)v4640;
const BV v4641=x_want; (void)v4641;
const BV v4642=b_concat(v4640,v4641); (void)v4642;
const BV v4643=bt(", got "); (void)v4643;
const BV v4644=b_concat(v4642,v4643); (void)v4644;
const BV v4645=x_got; (void)v4645;
const BV v4646=b_concat(v4644,v4645); (void)v4646;
const BV v4647=f_reject(v4639, v4646); (void)v4647;
}
return bi(0);}
BV f_requireEffect(BV x_c, BV x_effect){
(void)x_c;
(void)x_effect;
const BV v4648=x_effect; (void)v4648;
const BV v4649=bt(""); (void)v4649;
const BV v4650=bb(b_cmp(v4648,v4649)==0); (void)v4650;
BV v4651=v4650;
if(!v4650.i){
const BV v4652=x_effect; (void)v4652;
const BV v4653=bt("cpu"); (void)v4653;
const BV v4654=bb(b_cmp(v4652,v4653)==0); (void)v4654;
v4651=v4654;}
const BV v4655=v4651; (void)v4655;
if(v4655.i){
return bi(0);
}
const BV v4656=x_c; (void)v4656;
const BV v4657=bt("uses:"); (void)v4657;
const BV v4658=x_c; (void)v4658;
const BV v4659=bt("owner"); (void)v4659;
const BV v4660=f_number(v4658, v4659); (void)v4660;
const BV v4661=b_int_to_text(v4660); (void)v4661;
const BV v4662=b_concat(v4657,v4661); (void)v4662;
const BV v4663=bt(":"); (void)v4663;
const BV v4664=b_concat(v4662,v4663); (void)v4664;
const BV v4665=x_effect; (void)v4665;
const BV v4666=b_concat(v4664,v4665); (void)v4666;
const BV v4667=b_num("1"); (void)v4667;
const BV v4668=f_mark(v4656, v4666, v4667); (void)v4668;
const BV v4669=x_c; (void)v4669;
const BV v4670=b_field(v4669,6); (void)v4670;
const BV v4671=b_num("0"); (void)v4671;
const BV v4672=bb(b_cmp(v4670,v4671)==0); (void)v4672;
BV v4673=v4672;
if(!v4672.i){
const BV v4674=x_c; (void)v4674;
const BV v4675=b_field(v4674,8); (void)v4675;
BV v4676=v4675;
if(v4675.i){
const BV v4677=x_effect; (void)v4677;
const BV v4678=bt("concurrency"); (void)v4678;
const BV v4679=bb(b_cmp(v4677,v4678)==0); (void)v4679;
v4676=v4679;}
const BV v4680=v4676; (void)v4680;
v4673=v4680;}
const BV v4681=v4673; (void)v4681;
if(v4681.i){
return bi(0);
}
const BV v4682=x_c; (void)v4682;
const BV v4683=x_c; (void)v4683;
const BV v4684=b_field(v4683,6); (void)v4684;
const BV v4685=x_effect; (void)v4685;
const BV v4686=f_position(v4682, v4684, v4685); (void)v4686;
const BV v4687=b_num("0"); (void)v4687;
const BV v4688=bb(b_cmp(v4686,v4687)<0); (void)v4688;
if(v4688.i){
const BV v4689=x_c; (void)v4689;
const BV v4690=bt("effect "); (void)v4690;
const BV v4691=x_effect; (void)v4691;
const BV v4692=b_concat(v4690,v4691); (void)v4692;
const BV v4693=bt(" is not declared by the current function"); (void)v4693;
const BV v4694=b_concat(v4692,v4693); (void)v4694;
const BV v4695=f_reject(v4689, v4694); (void)v4695;
}
return bi(0);}
BV f_recordCall(BV x_c, BV x_target){
(void)x_c;
(void)x_target;
const BV v4696=x_c; (void)v4696;
const BV v4697=bt("calls"); (void)v4697;
const BV v4698=f_number(v4696, v4697); (void)v4698;
const BV v4699=b_num("1"); (void)v4699;
const BV v4700=bi((int32_t)((uint32_t)v4698.i+(uint32_t)v4699.i)); (void)v4700;
BV x_index=v4700; (void)x_index;
const BV v4701=x_c; (void)v4701;
const BV v4702=bt("calls"); (void)v4702;
const BV v4703=x_index; (void)v4703;
const BV v4704=f_mark(v4701, v4702, v4703); (void)v4704;
const BV v4705=x_index; (void)v4705;
const BV v4706=b_int_to_text(v4705); (void)v4706;
BV x_key=v4706; (void)x_key;
const BV v4707=x_c; (void)v4707;
const BV v4708=bt("caller:"); (void)v4708;
const BV v4709=x_key; (void)v4709;
const BV v4710=b_concat(v4708,v4709); (void)v4710;
const BV v4711=x_c; (void)v4711;
const BV v4712=bt("owner"); (void)v4712;
const BV v4713=f_number(v4711, v4712); (void)v4713;
const BV v4714=f_mark(v4707, v4710, v4713); (void)v4714;
const BV v4715=x_c; (void)v4715;
const BV v4716=bt("callee:"); (void)v4716;
const BV v4717=x_key; (void)v4717;
const BV v4718=b_concat(v4716,v4717); (void)v4718;
const BV v4719=x_target; (void)v4719;
const BV v4720=f_mark(v4715, v4718, v4719); (void)v4720;
return bi(0);}
BV f_resolveEffects(BV x_c){
(void)x_c;
const BV v4721=x_c; (void)v4721;
const BV v4722=bt("calls"); (void)v4722;
const BV v4723=f_number(v4721, v4722); (void)v4723;
const BV v4724=b_num("1"); (void)v4724;
const BV v4725=bi((int32_t)((uint32_t)v4723.i+(uint32_t)v4724.i)); (void)v4725;
BV x_limit=v4725; (void)x_limit;
const BV v4726=bb(1); (void)v4726;
BV x_changed=v4726; (void)x_changed;
for(;;){
const BV v4727=x_changed; (void)v4727;
if(!v4727.i)break;
const BV v4728=bb(0); (void)v4728;
x_changed=v4728;
const BV v4730=b_num("1"); (void)v4730;
const BV v4731=x_limit; (void)v4731;
for(int v4729=v4730.i;v4729<v4731.i;v4729++){
BV x_i=bi(v4729); (void)x_i;
const BV v4732=x_i; (void)v4732;
const BV v4733=b_int_to_text(v4732); (void)v4733;
BV x_key=v4733; (void)x_key;
const BV v4734=x_c; (void)v4734;
const BV v4735=bt("caller:"); (void)v4735;
const BV v4736=x_key; (void)v4736;
const BV v4737=b_concat(v4735,v4736); (void)v4737;
const BV v4738=f_number(v4734, v4737); (void)v4738;
BV x_caller=v4738; (void)x_caller;
const BV v4739=x_c; (void)v4739;
const BV v4740=bt("callee:"); (void)v4740;
const BV v4741=x_key; (void)v4741;
const BV v4742=b_concat(v4740,v4741); (void)v4742;
const BV v4743=f_number(v4739, v4742); (void)v4743;
BV x_target=v4743; (void)x_target;
BV v4745=b_group(B_ARRAY,3);
const BV v4746=bt("concurrency"); (void)v4746;
v4745.items[0]=v4746;
const BV v4747=bt("ffi"); (void)v4747;
v4745.items[1]=v4747;
const BV v4748=bt("io"); (void)v4748;
v4745.items[2]=v4748;
const BV v4749=v4745; (void)v4749;
for(int v4744=0;v4744<v4749.len;v4744++){
BV x_effect=v4749.items[v4744]; (void)x_effect;
const BV v4750=bt("uses:"); (void)v4750;
const BV v4751=x_caller; (void)v4751;
const BV v4752=b_int_to_text(v4751); (void)v4752;
const BV v4753=b_concat(v4750,v4752); (void)v4753;
const BV v4754=bt(":"); (void)v4754;
const BV v4755=b_concat(v4753,v4754); (void)v4755;
const BV v4756=x_effect; (void)v4756;
const BV v4757=b_concat(v4755,v4756); (void)v4757;
BV x_dest=v4757; (void)x_dest;
const BV v4758=x_c; (void)v4758;
const BV v4759=x_dest; (void)v4759;
const BV v4760=f_number(v4758, v4759); (void)v4760;
const BV v4761=b_num("0"); (void)v4761;
const BV v4762=bb(b_cmp(v4760,v4761)==0); (void)v4762;
BV v4763=v4762;
if(v4762.i){
const BV v4764=x_c; (void)v4764;
const BV v4765=bt("uses:"); (void)v4765;
const BV v4766=x_target; (void)v4766;
const BV v4767=b_int_to_text(v4766); (void)v4767;
const BV v4768=b_concat(v4765,v4767); (void)v4768;
const BV v4769=bt(":"); (void)v4769;
const BV v4770=b_concat(v4768,v4769); (void)v4770;
const BV v4771=x_effect; (void)v4771;
const BV v4772=b_concat(v4770,v4771); (void)v4772;
const BV v4773=f_number(v4764, v4772); (void)v4773;
const BV v4774=b_num("0"); (void)v4774;
const BV v4775=bb(b_cmp(v4773,v4774)!=0); (void)v4775;
v4763=v4775;}
const BV v4776=v4763; (void)v4776;
if(v4776.i){
const BV v4777=x_c; (void)v4777;
const BV v4778=x_dest; (void)v4778;
const BV v4779=b_num("1"); (void)v4779;
const BV v4780=f_mark(v4777, v4778, v4779); (void)v4780;
const BV v4781=bb(1); (void)v4781;
x_changed=v4781;
}
}
}
}
const BV v4783=b_num("1"); (void)v4783;
const BV v4784=x_limit; (void)v4784;
for(int v4782=v4783.i;v4782<v4784.i;v4782++){
BV x_i=bi(v4782); (void)x_i;
const BV v4785=x_i; (void)v4785;
const BV v4786=b_int_to_text(v4785); (void)v4786;
BV x_key=v4786; (void)x_key;
const BV v4787=x_c; (void)v4787;
const BV v4788=bt("caller:"); (void)v4788;
const BV v4789=x_key; (void)v4789;
const BV v4790=b_concat(v4788,v4789); (void)v4790;
const BV v4791=f_number(v4787, v4790); (void)v4791;
BV x_caller=v4791; (void)x_caller;
const BV v4792=x_c; (void)v4792;
const BV v4793=bt("callee:"); (void)v4793;
const BV v4794=x_key; (void)v4794;
const BV v4795=b_concat(v4793,v4794); (void)v4795;
const BV v4796=f_number(v4792, v4795); (void)v4796;
BV x_target=v4796; (void)x_target;
const BV v4797=x_c; (void)v4797;
BV x_inner=v4797; (void)x_inner;
const BV v4798=x_c; (void)v4798;
const BV v4799=bt("contract:"); (void)v4799;
const BV v4800=x_caller; (void)v4800;
const BV v4801=b_int_to_text(v4800); (void)v4801;
const BV v4802=b_concat(v4799,v4801); (void)v4802;
const BV v4803=f_number(v4798, v4802); (void)v4803;
x_inner=b_with(x_inner,6,v4803);
const BV v4804=x_c; (void)v4804;
const BV v4805=x_caller; (void)v4805;
const BV v4806=b_num("8"); (void)v4806;
const BV v4807=f_atom(v4804, v4805, v4806); (void)v4807;
const BV v4808=bt("true"); (void)v4808;
const BV v4809=bb(b_cmp(v4807,v4808)==0); (void)v4809;
x_inner=b_with(x_inner,8,v4809);
const BV v4810=x_c; (void)v4810;
const BV v4811=bt("owner"); (void)v4811;
const BV v4812=x_caller; (void)v4812;
const BV v4813=f_mark(v4810, v4811, v4812); (void)v4813;
BV v4815=b_group(B_ARRAY,3);
const BV v4816=bt("concurrency"); (void)v4816;
v4815.items[0]=v4816;
const BV v4817=bt("ffi"); (void)v4817;
v4815.items[1]=v4817;
const BV v4818=bt("io"); (void)v4818;
v4815.items[2]=v4818;
const BV v4819=v4815; (void)v4819;
for(int v4814=0;v4814<v4819.len;v4814++){
BV x_effect=v4819.items[v4814]; (void)x_effect;
const BV v4820=x_c; (void)v4820;
const BV v4821=bt("uses:"); (void)v4821;
const BV v4822=x_target; (void)v4822;
const BV v4823=b_int_to_text(v4822); (void)v4823;
const BV v4824=b_concat(v4821,v4823); (void)v4824;
const BV v4825=bt(":"); (void)v4825;
const BV v4826=b_concat(v4824,v4825); (void)v4826;
const BV v4827=x_effect; (void)v4827;
const BV v4828=b_concat(v4826,v4827); (void)v4828;
const BV v4829=f_number(v4820, v4828); (void)v4829;
const BV v4830=b_num("0"); (void)v4830;
const BV v4831=bb(b_cmp(v4829,v4830)!=0); (void)v4831;
if(v4831.i){
const BV v4832=x_inner; (void)v4832;
const BV v4833=x_effect; (void)v4833;
const BV v4834=f_requireEffect(v4832, v4833); (void)v4834;
}
}
}
return bi(0);}
BV f_subst(BV x_t, BV x_values){
(void)x_t;
(void)x_values;
const BV v4835=x_values; (void)v4835;
const BV v4836=x_t; (void)v4836;
const BV v4837=b_map_contains(v4835, v4836); (void)v4837;
if(v4837.i){
const BV v4838=x_values; (void)v4838;
const BV v4839=x_t; (void)v4839;
const BV v4840=b_at(v4838,v4839); (void)v4840;
return v4840;
}
const BV v4841=bt(""); (void)v4841;
BV x_args=v4841; (void)x_args;
const BV v4843=b_num("0"); (void)v4843;
const BV v4844=x_t; (void)v4844;
const BV v4845=f_typeCount(v4844); (void)v4845;
for(int v4842=v4843.i;v4842<v4845.i;v4842++){
BV x_i=bi(v4842); (void)x_i;
const BV v4846=x_args; (void)v4846;
const BV v4847=x_t; (void)v4847;
const BV v4848=x_i; (void)v4848;
const BV v4849=f_typeArg(v4847, v4848); (void)v4849;
const BV v4850=x_values; (void)v4850;
const BV v4851=f_subst(v4849, v4850); (void)v4851;
const BV v4852=f_appendType(v4846, v4851); (void)v4852;
x_args=v4852;
}
const BV v4853=x_t; (void)v4853;
const BV v4854=f_baseType(v4853); (void)v4854;
const BV v4855=x_args; (void)v4855;
const BV v4856=f_applied(v4854, v4855); (void)v4856;
return v4856;
return bi(0);}
BV f_unify(BV x_c, BV x_want, BV x_got, BV x_paramsNode, BV x_mapping){
(void)x_c;
(void)x_want;
(void)x_got;
(void)x_paramsNode;
(void)x_mapping;
const BV v4857=x_mapping; (void)v4857;
BV x_values=v4857; (void)x_values;
const BV v4858=x_c; (void)v4858;
const BV v4859=x_paramsNode; (void)v4859;
const BV v4860=x_want; (void)v4860;
const BV v4861=f_position(v4858, v4859, v4860); (void)v4861;
const BV v4862=b_num("0"); (void)v4862;
const BV v4863=bb(b_cmp(v4861,v4862)>=0); (void)v4863;
if(v4863.i){
const BV v4864=x_values; (void)v4864;
const BV v4865=x_want; (void)v4865;
const BV v4866=b_map_contains(v4864, v4865); (void)v4866;
if(v4866.i){
const BV v4867=x_values; (void)v4867;
const BV v4868=x_want; (void)v4868;
const BV v4869=b_at(v4867,v4868); (void)v4869;
const BV v4870=x_got; (void)v4870;
const BV v4871=bb(b_cmp(v4869,v4870)!=0); (void)v4871;
if(v4871.i){
const BV v4872=x_c; (void)v4872;
const BV v4873=bt("generic parameter "); (void)v4873;
const BV v4874=x_want; (void)v4874;
const BV v4875=b_concat(v4873,v4874); (void)v4875;
const BV v4876=bt(" inferred as both "); (void)v4876;
const BV v4877=b_concat(v4875,v4876); (void)v4877;
const BV v4878=x_values; (void)v4878;
const BV v4879=x_want; (void)v4879;
const BV v4880=b_at(v4878,v4879); (void)v4880;
const BV v4881=b_concat(v4877,v4880); (void)v4881;
const BV v4882=bt(" and "); (void)v4882;
const BV v4883=b_concat(v4881,v4882); (void)v4883;
const BV v4884=x_got; (void)v4884;
const BV v4885=b_concat(v4883,v4884); (void)v4885;
const BV v4886=f_reject(v4872, v4885); (void)v4886;
}
}else{
const BV v4887=x_values; (void)v4887;
const BV v4888=x_want; (void)v4888;
const BV v4889=x_got; (void)v4889;
b_put(v4887,v4888,v4889);
}
return bi(0);
}
const BV v4890=x_want; (void)v4890;
const BV v4891=f_baseType(v4890); (void)v4891;
const BV v4892=x_got; (void)v4892;
const BV v4893=f_baseType(v4892); (void)v4893;
const BV v4894=bb(b_cmp(v4891,v4893)==0); (void)v4894;
BV v4895=v4894;
if(v4894.i){
const BV v4896=x_want; (void)v4896;
const BV v4897=f_typeCount(v4896); (void)v4897;
const BV v4898=x_got; (void)v4898;
const BV v4899=f_typeCount(v4898); (void)v4899;
const BV v4900=bb(b_cmp(v4897,v4899)==0); (void)v4900;
v4895=v4900;}
const BV v4901=v4895; (void)v4901;
if(v4901.i){
const BV v4903=b_num("0"); (void)v4903;
const BV v4904=x_want; (void)v4904;
const BV v4905=f_typeCount(v4904); (void)v4905;
for(int v4902=v4903.i;v4902<v4905.i;v4902++){
BV x_i=bi(v4902); (void)x_i;
const BV v4906=x_c; (void)v4906;
const BV v4907=x_want; (void)v4907;
const BV v4908=x_i; (void)v4908;
const BV v4909=f_typeArg(v4907, v4908); (void)v4909;
const BV v4910=x_got; (void)v4910;
const BV v4911=x_i; (void)v4911;
const BV v4912=f_typeArg(v4910, v4911); (void)v4912;
const BV v4913=x_paramsNode; (void)v4913;
const BV v4914=x_values; (void)v4914;
const BV v4915=f_unify(v4906, v4909, v4912, v4913, v4914); (void)v4915;
}
}else{
const BV v4916=x_c; (void)v4916;
const BV v4917=x_want; (void)v4917;
const BV v4918=x_got; (void)v4918;
const BV v4919=f_requireType(v4916, v4917, v4918); (void)v4919;
}
return bi(0);}
BV f_specialize(BV x_c, BV x_decl, BV x_ty){
(void)x_c;
(void)x_decl;
(void)x_ty;
const BV v4920=b_map(); (void)v4920;
const BV v4921=bt("#"); (void)v4921;
const BV v4922=bt(""); (void)v4922;
b_put(v4920,v4921,v4922);
BV x_values=v4920; (void)x_values;
const BV v4923=x_c; (void)v4923;
const BV v4924=x_decl; (void)v4924;
const BV v4925=b_num("3"); (void)v4925;
const BV v4926=f_child(v4923, v4924, v4925); (void)v4926;
BV x_paramsNode=v4926; (void)x_paramsNode;
const BV v4928=b_num("0"); (void)v4928;
const BV v4929=x_c; (void)v4929;
const BV v4930=x_paramsNode; (void)v4930;
const BV v4931=f_arity(v4929, v4930); (void)v4931;
for(int v4927=v4928.i;v4927<v4931.i;v4927++){
BV x_i=bi(v4927); (void)x_i;
const BV v4932=x_ty; (void)v4932;
const BV v4933=x_i; (void)v4933;
const BV v4934=f_typeArg(v4932, v4933); (void)v4934;
BV x_arg=v4934; (void)x_arg;
const BV v4935=x_arg; (void)v4935;
const BV v4936=bt(""); (void)v4936;
const BV v4937=bb(b_cmp(v4935,v4936)!=0); (void)v4937;
if(v4937.i){
const BV v4938=x_values; (void)v4938;
const BV v4939=x_c; (void)v4939;
const BV v4940=x_paramsNode; (void)v4940;
const BV v4941=x_i; (void)v4941;
const BV v4942=f_atom(v4939, v4940, v4941); (void)v4942;
const BV v4943=x_arg; (void)v4943;
b_put(v4938,v4942,v4943);
}
}
const BV v4944=x_values; (void)v4944;
return v4944;
return bi(0);}
BV f_unsignedType(BV x_t){
(void)x_t;
const BV v4945=x_t; (void)v4945;
const BV v4946=bt("UInt8"); (void)v4946;
const BV v4947=bb(b_cmp(v4945,v4946)==0); (void)v4947;
BV v4948=v4947;
if(!v4947.i){
const BV v4949=x_t; (void)v4949;
const BV v4950=bt("UInt16"); (void)v4950;
const BV v4951=bb(b_cmp(v4949,v4950)==0); (void)v4951;
v4948=v4951;}
const BV v4952=v4948; (void)v4952;
BV v4953=v4952;
if(!v4952.i){
const BV v4954=x_t; (void)v4954;
const BV v4955=bt("UInt32"); (void)v4955;
const BV v4956=bb(b_cmp(v4954,v4955)==0); (void)v4956;
v4953=v4956;}
const BV v4957=v4953; (void)v4957;
BV v4958=v4957;
if(!v4957.i){
const BV v4959=x_t; (void)v4959;
const BV v4960=bt("UInt64"); (void)v4960;
const BV v4961=bb(b_cmp(v4959,v4960)==0); (void)v4961;
v4958=v4961;}
const BV v4962=v4958; (void)v4962;
return v4962;
return bi(0);}
BV f_fitsUnsigned(BV x_value, BV x_t){
(void)x_value;
(void)x_t;
const BV v4963=bt("18446744073709551615"); (void)v4963;
BV x_limit=v4963; (void)x_limit;
const BV v4964=b_num("16"); (void)v4964;
BV x_digits=v4964; (void)x_digits;
const BV v4965=x_t; (void)v4965;
const BV v4966=bt("UInt8"); (void)v4966;
const BV v4967=bb(b_cmp(v4965,v4966)==0); (void)v4967;
if(v4967.i){
const BV v4968=bt("255"); (void)v4968;
x_limit=v4968;
const BV v4969=b_num("2"); (void)v4969;
x_digits=v4969;
}
const BV v4970=x_t; (void)v4970;
const BV v4971=bt("UInt16"); (void)v4971;
const BV v4972=bb(b_cmp(v4970,v4971)==0); (void)v4972;
if(v4972.i){
const BV v4973=bt("65535"); (void)v4973;
x_limit=v4973;
const BV v4974=b_num("4"); (void)v4974;
x_digits=v4974;
}
const BV v4975=x_t; (void)v4975;
const BV v4976=bt("UInt32"); (void)v4976;
const BV v4977=bb(b_cmp(v4975,v4976)==0); (void)v4977;
if(v4977.i){
const BV v4978=bt("4294967295"); (void)v4978;
x_limit=v4978;
const BV v4979=b_num("8"); (void)v4979;
x_digits=v4979;
}
const BV v4980=x_value; (void)v4980;
const BV v4981=b_num("1"); (void)v4981;
const BV v4982=b_text_byte_at(v4980, v4981); (void)v4982;
const BV v4983=b_num("120"); (void)v4983;
const BV v4984=bb(b_cmp(v4982,v4983)==0); (void)v4984;
BV v4985=v4984;
if(!v4984.i){
const BV v4986=x_value; (void)v4986;
const BV v4987=b_num("1"); (void)v4987;
const BV v4988=b_text_byte_at(v4986, v4987); (void)v4988;
const BV v4989=b_num("88"); (void)v4989;
const BV v4990=bb(b_cmp(v4988,v4989)==0); (void)v4990;
v4985=v4990;}
const BV v4991=v4985; (void)v4991;
BV x_hexadecimal=v4991; (void)x_hexadecimal;
const BV v4992=b_num("0"); (void)v4992;
BV x_i=v4992; (void)x_i;
const BV v4993=x_hexadecimal; (void)v4993;
if(v4993.i){
const BV v4994=b_num("2"); (void)v4994;
x_i=v4994;
}
for(;;){
const BV v4995=x_value; (void)v4995;
const BV v4996=x_i; (void)v4996;
const BV v4997=b_text_byte_at(v4995, v4996); (void)v4997;
const BV v4998=b_num("48"); (void)v4998;
const BV v4999=bb(b_cmp(v4997,v4998)==0); (void)v4999;
if(!v4999.i)break;
const BV v5000=x_i; (void)v5000;
const BV v5001=b_num("1"); (void)v5001;
const BV v5002=bi((int32_t)((uint32_t)v5000.i+(uint32_t)v5001.i)); (void)v5002;
x_i=v5002;
}
const BV v5003=x_value; (void)v5003;
const BV v5004=b_text_len(v5003); (void)v5004;
const BV v5005=x_i; (void)v5005;
const BV v5006=bi((int32_t)((uint32_t)v5004.i-(uint32_t)v5005.i)); (void)v5006;
BV x_size=v5006; (void)x_size;
const BV v5007=x_hexadecimal; (void)v5007;
if(v5007.i){
const BV v5008=x_size; (void)v5008;
const BV v5009=x_digits; (void)v5009;
const BV v5010=bb(b_cmp(v5008,v5009)<=0); (void)v5010;
return v5010;
}
const BV v5011=x_size; (void)v5011;
const BV v5012=x_limit; (void)v5012;
const BV v5013=b_text_len(v5012); (void)v5013;
const BV v5014=bb(b_cmp(v5011,v5013)!=0); (void)v5014;
if(v5014.i){
const BV v5015=x_size; (void)v5015;
const BV v5016=x_limit; (void)v5016;
const BV v5017=b_text_len(v5016); (void)v5017;
const BV v5018=bb(b_cmp(v5015,v5017)<0); (void)v5018;
return v5018;
}
const BV v5020=b_num("0"); (void)v5020;
const BV v5021=x_size; (void)v5021;
for(int v5019=v5020.i;v5019<v5021.i;v5019++){
BV x_j=bi(v5019); (void)x_j;
const BV v5022=x_value; (void)v5022;
const BV v5023=x_i; (void)v5023;
const BV v5024=x_j; (void)v5024;
const BV v5025=bi((int32_t)((uint32_t)v5023.i+(uint32_t)v5024.i)); (void)v5025;
const BV v5026=b_text_byte_at(v5022, v5025); (void)v5026;
BV x_a=v5026; (void)x_a;
const BV v5027=x_limit; (void)v5027;
const BV v5028=x_j; (void)v5028;
const BV v5029=b_text_byte_at(v5027, v5028); (void)v5029;
BV x_b=v5029; (void)x_b;
const BV v5030=x_a; (void)v5030;
const BV v5031=x_b; (void)v5031;
const BV v5032=bb(b_cmp(v5030,v5031)!=0); (void)v5032;
if(v5032.i){
const BV v5033=x_a; (void)v5033;
const BV v5034=x_b; (void)v5034;
const BV v5035=bb(b_cmp(v5033,v5034)<0); (void)v5035;
return v5035;
}
}
const BV v5036=bb(1); (void)v5036;
return v5036;
return bi(0);}
BV f_isRef(BV x_t){
(void)x_t;
const BV v5037=x_t; (void)v5037;
const BV v5038=f_baseType(v5037); (void)v5038;
const BV v5039=bt("Ref"); (void)v5039;
const BV v5040=bb(b_cmp(v5038,v5039)==0); (void)v5040;
BV v5041=v5040;
if(!v5040.i){
const BV v5042=x_t; (void)v5042;
const BV v5043=f_baseType(v5042); (void)v5043;
const BV v5044=bt("MutRef"); (void)v5044;
const BV v5045=bb(b_cmp(v5043,v5044)==0); (void)v5045;
v5041=v5045;}
const BV v5046=v5041; (void)v5046;
return v5046;
return bi(0);}
BV f_targetType(BV x_t){
(void)x_t;
const BV v5047=x_t; (void)v5047;
const BV v5048=f_isRef(v5047); (void)v5048;
if(v5048.i){
const BV v5049=x_t; (void)v5049;
const BV v5050=b_num("0"); (void)v5050;
const BV v5051=f_typeArg(v5049, v5050); (void)v5051;
return v5051;
}
const BV v5052=x_t; (void)v5052;
return v5052;
return bi(0);}
BV f_rootNode(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v5053=x_n; (void)v5053;
BV x_k=v5053; (void)x_k;
for(;;){
const BV v5054=x_c; (void)v5054;
const BV v5055=x_k; (void)v5055;
const BV v5056=f_tag(v5054, v5055); (void)v5056;
const BV v5057=bt("FieldExpr"); (void)v5057;
const BV v5058=bb(b_cmp(v5056,v5057)==0); (void)v5058;
BV v5059=v5058;
if(!v5058.i){
const BV v5060=x_c; (void)v5060;
const BV v5061=x_k; (void)v5061;
const BV v5062=f_tag(v5060, v5061); (void)v5062;
const BV v5063=bt("IndexExpr"); (void)v5063;
const BV v5064=bb(b_cmp(v5062,v5063)==0); (void)v5064;
v5059=v5064;}
const BV v5065=v5059; (void)v5065;
if(!v5065.i)break;
const BV v5066=x_c; (void)v5066;
const BV v5067=x_k; (void)v5067;
const BV v5068=b_num("1"); (void)v5068;
const BV v5069=f_child(v5066, v5067, v5068); (void)v5069;
x_k=v5069;
}
const BV v5070=x_k; (void)v5070;
return v5070;
return bi(0);}
BV f_binaryType(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v5071=x_c; (void)v5071;
const BV v5072=x_n; (void)v5072;
const BV v5073=b_num("1"); (void)v5073;
const BV v5074=f_child(v5071, v5072, v5073); (void)v5074;
BV x_lhs=v5074; (void)x_lhs;
const BV v5075=x_c; (void)v5075;
const BV v5076=x_n; (void)v5076;
const BV v5077=b_num("3"); (void)v5077;
const BV v5078=f_child(v5075, v5076, v5077); (void)v5078;
BV x_rhs=v5078; (void)x_rhs;
const BV v5079=x_c; (void)v5079;
const BV v5080=x_n; (void)v5080;
const BV v5081=b_num("2"); (void)v5081;
const BV v5082=f_atom(v5079, v5080, v5081); (void)v5082;
BV x_op=v5082; (void)x_op;
const BV v5083=x_c; (void)v5083;
const BV v5084=x_lhs; (void)v5084;
const BV v5085=bt(""); (void)v5085;
const BV v5086=f_inferNode(v5083, v5084, v5085); (void)v5086;
BV x_l=v5086; (void)x_l;
const BV v5087=x_c; (void)v5087;
const BV v5088=x_rhs; (void)v5088;
const BV v5089=bt(""); (void)v5089;
const BV v5090=f_inferNode(v5087, v5088, v5089); (void)v5090;
BV x_r=v5090; (void)x_r;
const BV v5091=x_l; (void)v5091;
const BV v5092=f_unsignedType(v5091); (void)v5092;
BV v5093=v5092;
if(v5092.i){
const BV v5094=x_c; (void)v5094;
const BV v5095=x_rhs; (void)v5095;
const BV v5096=f_tag(v5094, v5095); (void)v5096;
const BV v5097=bt("IntLiteral"); (void)v5097;
const BV v5098=bb(b_cmp(v5096,v5097)==0); (void)v5098;
v5093=v5098;}
const BV v5099=v5093; (void)v5099;
if(v5099.i){
const BV v5100=x_l; (void)v5100;
x_r=v5100;
}
const BV v5101=x_r; (void)v5101;
const BV v5102=f_unsignedType(v5101); (void)v5102;
BV v5103=v5102;
if(v5102.i){
const BV v5104=x_c; (void)v5104;
const BV v5105=x_lhs; (void)v5105;
const BV v5106=f_tag(v5104, v5105); (void)v5106;
const BV v5107=bt("IntLiteral"); (void)v5107;
const BV v5108=bb(b_cmp(v5106,v5107)==0); (void)v5108;
v5103=v5108;}
const BV v5109=v5103; (void)v5109;
if(v5109.i){
const BV v5110=x_r; (void)v5110;
x_l=v5110;
}
const BV v5111=x_op; (void)v5111;
const BV v5112=bt("&&"); (void)v5112;
const BV v5113=bb(b_cmp(v5111,v5112)==0); (void)v5113;
BV v5114=v5113;
if(!v5113.i){
const BV v5115=x_op; (void)v5115;
const BV v5116=bt("||"); (void)v5116;
const BV v5117=bb(b_cmp(v5115,v5116)==0); (void)v5117;
v5114=v5117;}
const BV v5118=v5114; (void)v5118;
if(v5118.i){
const BV v5119=x_c; (void)v5119;
const BV v5120=bt("Bool"); (void)v5120;
const BV v5121=x_l; (void)v5121;
const BV v5122=f_requireType(v5119, v5120, v5121); (void)v5122;
const BV v5123=x_c; (void)v5123;
const BV v5124=bt("Bool"); (void)v5124;
const BV v5125=x_r; (void)v5125;
const BV v5126=f_requireType(v5123, v5124, v5125); (void)v5126;
const BV v5127=bt("Bool"); (void)v5127;
return v5127;
}
const BV v5128=x_op; (void)v5128;
const BV v5129=f_power(v5128); (void)v5129;
const BV v5130=b_num("4"); (void)v5130;
const BV v5131=bb(b_cmp(v5129,v5130)<=0); (void)v5131;
if(v5131.i){
const BV v5132=x_c; (void)v5132;
const BV v5133=x_l; (void)v5133;
const BV v5134=x_r; (void)v5134;
const BV v5135=f_requireType(v5132, v5133, v5134); (void)v5135;
const BV v5136=bt("Bool"); (void)v5136;
return v5136;
}
const BV v5137=x_op; (void)v5137;
const BV v5138=bt("+"); (void)v5138;
const BV v5139=bb(b_cmp(v5137,v5138)==0); (void)v5139;
BV v5140=v5139;
if(v5139.i){
const BV v5141=x_l; (void)v5141;
const BV v5142=bt("Text"); (void)v5142;
const BV v5143=bb(b_cmp(v5141,v5142)==0); (void)v5143;
BV v5144=v5143;
if(v5143.i){
const BV v5145=x_r; (void)v5145;
const BV v5146=bt("Text"); (void)v5146;
const BV v5147=bb(b_cmp(v5145,v5146)==0); (void)v5147;
BV v5148=v5147;
if(!v5147.i){
const BV v5149=x_r; (void)v5149;
const BV v5150=bt("Char"); (void)v5150;
const BV v5151=bb(b_cmp(v5149,v5150)==0); (void)v5151;
v5148=v5151;}
const BV v5152=v5148; (void)v5152;
v5144=v5152;}
const BV v5153=v5144; (void)v5153;
BV v5154=v5153;
if(!v5153.i){
const BV v5155=x_l; (void)v5155;
const BV v5156=bt("Char"); (void)v5156;
const BV v5157=bb(b_cmp(v5155,v5156)==0); (void)v5157;
BV v5158=v5157;
if(v5157.i){
const BV v5159=x_r; (void)v5159;
const BV v5160=bt("Text"); (void)v5160;
const BV v5161=bb(b_cmp(v5159,v5160)==0); (void)v5161;
v5158=v5161;}
const BV v5162=v5158; (void)v5162;
v5154=v5162;}
const BV v5163=v5154; (void)v5163;
v5140=v5163;}
const BV v5164=v5140; (void)v5164;
if(v5164.i){
const BV v5165=bt("Text"); (void)v5165;
return v5165;
}
const BV v5166=x_op; (void)v5166;
const BV v5167=f_power(v5166); (void)v5167;
const BV v5168=b_num("8"); (void)v5168;
const BV v5169=bb(b_cmp(v5167,v5168)<=0); (void)v5169;
if(v5169.i){
const BV v5170=x_l; (void)v5170;
const BV v5171=x_r; (void)v5171;
const BV v5172=bb(b_cmp(v5170,v5171)!=0); (void)v5172;
BV v5173=v5172;
if(!v5172.i){
const BV v5174=x_l; (void)v5174;
const BV v5175=bt("Int32"); (void)v5175;
const BV v5176=bb(b_cmp(v5174,v5175)!=0); (void)v5176;
BV v5177=v5176;
if(v5176.i){
const BV v5178=x_l; (void)v5178;
const BV v5179=f_unsignedType(v5178); (void)v5179;
const BV v5180=bb(!v5179.i); (void)v5180;
v5177=v5180;}
const BV v5181=v5177; (void)v5181;
v5173=v5181;}
const BV v5182=v5173; (void)v5182;
if(v5182.i){
const BV v5183=x_c; (void)v5183;
const BV v5184=bt("bitwise operands must have the same integer type"); (void)v5184;
const BV v5185=f_reject(v5183, v5184); (void)v5185;
return v5185;
}
}else{
const BV v5186=x_l; (void)v5186;
const BV v5187=x_r; (void)v5187;
const BV v5188=bb(b_cmp(v5186,v5187)!=0); (void)v5188;
BV v5189=v5188;
if(!v5188.i){
const BV v5190=x_l; (void)v5190;
const BV v5191=bt("Int32"); (void)v5191;
const BV v5192=bb(b_cmp(v5190,v5191)!=0); (void)v5192;
BV v5193=v5192;
if(v5192.i){
const BV v5194=x_l; (void)v5194;
const BV v5195=bt("Float64"); (void)v5195;
const BV v5196=bb(b_cmp(v5194,v5195)!=0); (void)v5196;
v5193=v5196;}
const BV v5197=v5193; (void)v5197;
BV v5198=v5197;
if(v5197.i){
const BV v5199=x_l; (void)v5199;
const BV v5200=f_unsignedType(v5199); (void)v5200;
const BV v5201=bb(!v5200.i); (void)v5201;
v5198=v5201;}
const BV v5202=v5198; (void)v5202;
v5189=v5202;}
const BV v5203=v5189; (void)v5203;
if(v5203.i){
const BV v5204=x_c; (void)v5204;
const BV v5205=bt("arithmetic operands must have the same numeric type"); (void)v5205;
const BV v5206=f_reject(v5204, v5205); (void)v5206;
return v5206;
}
}
const BV v5207=x_l; (void)v5207;
return v5207;
return bi(0);}
BV f_indexType(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v5208=x_c; (void)v5208;
const BV v5209=x_c; (void)v5209;
const BV v5210=x_n; (void)v5210;
const BV v5211=b_num("1"); (void)v5211;
const BV v5212=f_child(v5209, v5210, v5211); (void)v5212;
const BV v5213=bt(""); (void)v5213;
const BV v5214=f_inferNode(v5208, v5212, v5213); (void)v5214;
BV x_raw=v5214; (void)x_raw;
const BV v5215=x_raw; (void)v5215;
const BV v5216=f_targetType(v5215); (void)v5216;
BV x_collection=v5216; (void)x_collection;
const BV v5217=x_collection; (void)v5217;
const BV v5218=f_baseType(v5217); (void)v5218;
BV x_base=v5218; (void)x_base;
const BV v5219=x_c; (void)v5219;
const BV v5220=x_n; (void)v5220;
const BV v5221=b_num("2"); (void)v5221;
const BV v5222=f_child(v5219, v5220, v5221); (void)v5222;
BV x_key=v5222; (void)x_key;
const BV v5223=x_c; (void)v5223;
const BV v5224=x_key; (void)v5224;
const BV v5225=bt(""); (void)v5225;
const BV v5226=f_inferNode(v5223, v5224, v5225); (void)v5226;
BV x_idx=v5226; (void)x_idx;
const BV v5227=x_base; (void)v5227;
const BV v5228=bt("PyValue"); (void)v5228;
const BV v5229=bb(b_cmp(v5227,v5228)==0); (void)v5229;
if(v5229.i){
const BV v5230=x_c; (void)v5230;
const BV v5231=bt("ffi"); (void)v5231;
const BV v5232=f_requireEffect(v5230, v5231); (void)v5232;
const BV v5233=x_idx; (void)v5233;
const BV v5234=bt("Int32"); (void)v5234;
const BV v5235=bb(b_cmp(v5233,v5234)!=0); (void)v5235;
BV v5236=v5235;
if(v5235.i){
const BV v5237=x_idx; (void)v5237;
const BV v5238=bt("Text"); (void)v5238;
const BV v5239=bb(b_cmp(v5237,v5238)!=0); (void)v5239;
v5236=v5239;}
const BV v5240=v5236; (void)v5240;
BV v5241=v5240;
if(v5240.i){
const BV v5242=x_idx; (void)v5242;
const BV v5243=bt("PyValue"); (void)v5243;
const BV v5244=bb(b_cmp(v5242,v5243)!=0); (void)v5244;
v5241=v5244;}
const BV v5245=v5241; (void)v5245;
if(v5245.i){
const BV v5246=x_c; (void)v5246;
const BV v5247=bt("PyValue index must be Int32, Text, or PyValue"); (void)v5247;
const BV v5248=f_reject(v5246, v5247); (void)v5248;
return v5248;
}
const BV v5249=bt("PyValue"); (void)v5249;
return v5249;
}
const BV v5250=x_base; (void)v5250;
const BV v5251=bt("Map"); (void)v5251;
const BV v5252=bb(b_cmp(v5250,v5251)==0); (void)v5252;
if(v5252.i){
const BV v5253=x_c; (void)v5253;
const BV v5254=x_collection; (void)v5254;
const BV v5255=b_num("0"); (void)v5255;
const BV v5256=f_typeArg(v5254, v5255); (void)v5256;
const BV v5257=x_idx; (void)v5257;
const BV v5258=f_requireType(v5253, v5256, v5257); (void)v5258;
const BV v5259=x_collection; (void)v5259;
const BV v5260=b_num("1"); (void)v5260;
const BV v5261=f_typeArg(v5259, v5260); (void)v5261;
return v5261;
}
const BV v5262=x_base; (void)v5262;
const BV v5263=bt("Array"); (void)v5263;
const BV v5264=bb(b_cmp(v5262,v5263)==0); (void)v5264;
if(v5264.i){
const BV v5265=x_c; (void)v5265;
const BV v5266=bt("Int32"); (void)v5266;
const BV v5267=x_idx; (void)v5267;
const BV v5268=f_requireType(v5265, v5266, v5267); (void)v5268;
const BV v5269=x_collection; (void)v5269;
const BV v5270=b_num("0"); (void)v5270;
const BV v5271=f_typeArg(v5269, v5270); (void)v5271;
return v5271;
}
const BV v5272=x_base; (void)v5272;
const BV v5273=bt("Tuple"); (void)v5273;
const BV v5274=bb(b_cmp(v5272,v5273)==0); (void)v5274;
if(v5274.i){
const BV v5275=x_c; (void)v5275;
const BV v5276=bt("Int32"); (void)v5276;
const BV v5277=x_idx; (void)v5277;
const BV v5278=f_requireType(v5275, v5276, v5277); (void)v5278;
const BV v5279=x_c; (void)v5279;
const BV v5280=x_key; (void)v5280;
const BV v5281=f_tag(v5279, v5280); (void)v5281;
const BV v5282=bt("IntLiteral"); (void)v5282;
const BV v5283=bb(b_cmp(v5281,v5282)!=0); (void)v5283;
if(v5283.i){
const BV v5284=x_c; (void)v5284;
const BV v5285=bt("tuple index must be an integer literal"); (void)v5285;
const BV v5286=f_reject(v5284, v5285); (void)v5286;
return v5286;
}
const BV v5287=x_c; (void)v5287;
const BV v5288=x_key; (void)v5288;
const BV v5289=b_num("1"); (void)v5289;
const BV v5290=f_atom(v5287, v5288, v5289); (void)v5290;
BV x_value=v5290; (void)x_value;
const BV v5292=b_num("0"); (void)v5292;
const BV v5293=x_collection; (void)v5293;
const BV v5294=f_typeCount(v5293); (void)v5294;
for(int v5291=v5292.i;v5291<v5294.i;v5291++){
BV x_i=bi(v5291); (void)x_i;
const BV v5295=x_value; (void)v5295;
const BV v5296=x_i; (void)v5296;
const BV v5297=b_int_to_text(v5296); (void)v5297;
const BV v5298=bb(b_cmp(v5295,v5297)==0); (void)v5298;
if(v5298.i){
const BV v5299=x_collection; (void)v5299;
const BV v5300=x_i; (void)v5300;
const BV v5301=f_typeArg(v5299, v5300); (void)v5301;
return v5301;
}
}
const BV v5302=x_c; (void)v5302;
const BV v5303=bt("tuple index out of bounds: "); (void)v5303;
const BV v5304=x_value; (void)v5304;
const BV v5305=b_concat(v5303,v5304); (void)v5305;
const BV v5306=f_reject(v5302, v5305); (void)v5306;
return v5306;
}
const BV v5307=x_c; (void)v5307;
const BV v5308=bt("indexing expects Array<T>, Tuple<...>, or Map<K,V>"); (void)v5308;
const BV v5309=f_reject(v5307, v5308); (void)v5309;
return v5309;
return bi(0);}
BV f_memberType(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v5310=x_c; (void)v5310;
const BV v5311=x_n; (void)v5311;
const BV v5312=b_num("1"); (void)v5312;
const BV v5313=f_child(v5310, v5311, v5312); (void)v5313;
BV x_obj=v5313; (void)x_obj;
const BV v5314=x_c; (void)v5314;
const BV v5315=x_n; (void)v5315;
const BV v5316=b_num("2"); (void)v5316;
const BV v5317=f_atom(v5314, v5315, v5316); (void)v5317;
BV x_field=v5317; (void)x_field;
const BV v5318=x_c; (void)v5318;
const BV v5319=x_obj; (void)v5319;
const BV v5320=f_tag(v5318, v5319); (void)v5320;
const BV v5321=bt("NameExpr"); (void)v5321;
const BV v5322=bb(b_cmp(v5320,v5321)==0); (void)v5322;
BV v5323=v5322;
if(v5322.i){
const BV v5324=x_c; (void)v5324;
const BV v5325=bt("enum:"); (void)v5325;
const BV v5326=x_c; (void)v5326;
const BV v5327=x_obj; (void)v5327;
const BV v5328=b_num("1"); (void)v5328;
const BV v5329=f_atom(v5326, v5327, v5328); (void)v5329;
const BV v5330=b_concat(v5325,v5329); (void)v5330;
const BV v5331=f_number(v5324, v5330); (void)v5331;
const BV v5332=b_num("0"); (void)v5332;
const BV v5333=bb(b_cmp(v5331,v5332)!=0); (void)v5333;
v5323=v5333;}
const BV v5334=v5323; (void)v5334;
if(v5334.i){
const BV v5335=x_c; (void)v5335;
const BV v5336=x_c; (void)v5336;
const BV v5337=x_obj; (void)v5337;
const BV v5338=b_num("1"); (void)v5338;
const BV v5339=f_atom(v5336, v5337, v5338); (void)v5339;
const BV v5340=x_field; (void)v5340;
const BV v5341=b_num("0"); (void)v5341;
const BV v5342=f_variantType(v5335, v5339, v5340, v5341); (void)v5342;
return v5342;
}
const BV v5343=x_c; (void)v5343;
const BV v5344=x_obj; (void)v5344;
const BV v5345=bt(""); (void)v5345;
const BV v5346=f_inferNode(v5343, v5344, v5345); (void)v5346;
const BV v5347=f_targetType(v5346); (void)v5347;
BV x_ty=v5347; (void)x_ty;
const BV v5348=x_ty; (void)v5348;
const BV v5349=bt("PyValue"); (void)v5349;
const BV v5350=bb(b_cmp(v5348,v5349)==0); (void)v5350;
if(v5350.i){
const BV v5351=x_c; (void)v5351;
const BV v5352=bt("ffi"); (void)v5352;
const BV v5353=f_requireEffect(v5351, v5352); (void)v5353;
const BV v5354=x_ty; (void)v5354;
return v5354;
}
const BV v5355=x_c; (void)v5355;
const BV v5356=bt("record:"); (void)v5356;
const BV v5357=x_ty; (void)v5357;
const BV v5358=f_baseType(v5357); (void)v5358;
const BV v5359=b_concat(v5356,v5358); (void)v5359;
const BV v5360=f_number(v5355, v5359); (void)v5360;
BV x_decl=v5360; (void)x_decl;
const BV v5361=x_decl; (void)v5361;
const BV v5362=b_num("0"); (void)v5362;
const BV v5363=bb(b_cmp(v5361,v5362)==0); (void)v5363;
if(v5363.i){
const BV v5364=x_c; (void)v5364;
const BV v5365=bt("field access expects a record, got "); (void)v5365;
const BV v5366=x_ty; (void)v5366;
const BV v5367=b_concat(v5365,v5366); (void)v5367;
const BV v5368=f_reject(v5364, v5367); (void)v5368;
return v5368;
}
const BV v5369=x_c; (void)v5369;
const BV v5370=x_c; (void)v5370;
const BV v5371=x_decl; (void)v5371;
const BV v5372=b_num("2"); (void)v5372;
const BV v5373=f_child(v5370, v5371, v5372); (void)v5373;
const BV v5374=x_field; (void)v5374;
const BV v5375=f_findItem(v5369, v5373, v5374); (void)v5375;
BV x_entry=v5375; (void)x_entry;
const BV v5376=x_entry; (void)v5376;
const BV v5377=b_num("0"); (void)v5377;
const BV v5378=bb(b_cmp(v5376,v5377)==0); (void)v5378;
if(v5378.i){
const BV v5379=x_c; (void)v5379;
const BV v5380=bt("record "); (void)v5380;
const BV v5381=x_ty; (void)v5381;
const BV v5382=f_baseType(v5381); (void)v5382;
const BV v5383=b_concat(v5380,v5382); (void)v5383;
const BV v5384=bt(" has no field "); (void)v5384;
const BV v5385=b_concat(v5383,v5384); (void)v5385;
const BV v5386=x_field; (void)v5386;
const BV v5387=b_concat(v5385,v5386); (void)v5387;
const BV v5388=f_reject(v5379, v5387); (void)v5388;
return v5388;
}
const BV v5389=x_c; (void)v5389;
const BV v5390=x_entry; (void)v5390;
const BV v5391=b_num("2"); (void)v5391;
const BV v5392=f_typeAt(v5389, v5390, v5391); (void)v5392;
const BV v5393=x_c; (void)v5393;
const BV v5394=x_decl; (void)v5394;
const BV v5395=x_ty; (void)v5395;
const BV v5396=f_specialize(v5393, v5394, v5395); (void)v5396;
const BV v5397=f_subst(v5392, v5396); (void)v5397;
return v5397;
return bi(0);}
BV f_constructed(BV x_c, BV x_decl, BV x_mapping, BV x_emptyOK){
(void)x_c;
(void)x_decl;
(void)x_mapping;
(void)x_emptyOK;
const BV v5398=x_c; (void)v5398;
const BV v5399=x_decl; (void)v5399;
const BV v5400=b_num("1"); (void)v5400;
const BV v5401=f_atom(v5398, v5399, v5400); (void)v5401;
BV x_name=v5401; (void)x_name;
const BV v5402=x_c; (void)v5402;
const BV v5403=x_c; (void)v5403;
const BV v5404=x_decl; (void)v5404;
const BV v5405=b_num("3"); (void)v5405;
const BV v5406=f_child(v5403, v5404, v5405); (void)v5406;
const BV v5407=b_num("0"); (void)v5407;
const BV v5408=f_child(v5402, v5406, v5407); (void)v5408;
BV x_p=v5408; (void)x_p;
const BV v5409=bt(""); (void)v5409;
BV x_args=v5409; (void)x_args;
for(;;){
const BV v5410=x_p; (void)v5410;
const BV v5411=b_num("0"); (void)v5411;
const BV v5412=bb(b_cmp(v5410,v5411)!=0); (void)v5412;
if(!v5412.i)break;
const BV v5413=x_c; (void)v5413;
const BV v5414=b_field(v5413,0); (void)v5414;
const BV v5415=x_p; (void)v5415;
const BV v5416=b_at(v5414,v5415); (void)v5416;
BV x_key=v5416; (void)x_key;
const BV v5417=x_mapping; (void)v5417;
const BV v5418=x_key; (void)v5418;
const BV v5419=b_map_contains(v5417, v5418); (void)v5419;
if(v5419.i){
const BV v5420=x_args; (void)v5420;
const BV v5421=x_mapping; (void)v5421;
const BV v5422=x_key; (void)v5422;
const BV v5423=b_at(v5421,v5422); (void)v5423;
const BV v5424=f_appendType(v5420, v5423); (void)v5424;
x_args=v5424;
}else{
const BV v5425=x_emptyOK; (void)v5425;
if(v5425.i){
const BV v5426=x_args; (void)v5426;
const BV v5427=bt("Any"); (void)v5427;
const BV v5428=f_appendType(v5426, v5427); (void)v5428;
x_args=v5428;
}else{
const BV v5429=x_c; (void)v5429;
const BV v5430=x_decl; (void)v5430;
const BV v5431=f_tag(v5429, v5430); (void)v5431;
const BV v5432=bt("RecordDecl"); (void)v5432;
const BV v5433=bb(b_cmp(v5431,v5432)==0); (void)v5433;
if(v5433.i){
const BV v5434=x_c; (void)v5434;
const BV v5435=bt("cannot infer generic parameters for record "); (void)v5435;
const BV v5436=x_name; (void)v5436;
const BV v5437=b_concat(v5435,v5436); (void)v5437;
const BV v5438=f_reject(v5434, v5437); (void)v5438;
return v5438;
}
const BV v5439=x_c; (void)v5439;
const BV v5440=bt("cannot infer generic parameters for enum "); (void)v5440;
const BV v5441=x_name; (void)v5441;
const BV v5442=b_concat(v5440,v5441); (void)v5442;
const BV v5443=f_reject(v5439, v5442); (void)v5443;
return v5443;
}
}
const BV v5444=x_c; (void)v5444;
const BV v5445=x_p; (void)v5445;
const BV v5446=f_sibling(v5444, v5445); (void)v5446;
x_p=v5446;
}
const BV v5447=x_name; (void)v5447;
const BV v5448=x_args; (void)v5448;
const BV v5449=f_applied(v5447, v5448); (void)v5449;
return v5449;
return bi(0);}
BV f_variantType(BV x_c, BV x_name, BV x_field, BV x_args){
(void)x_c;
(void)x_name;
(void)x_field;
(void)x_args;
const BV v5450=x_c; (void)v5450;
const BV v5451=bt("enum:"); (void)v5451;
const BV v5452=x_name; (void)v5452;
const BV v5453=b_concat(v5451,v5452); (void)v5453;
const BV v5454=f_number(v5450, v5453); (void)v5454;
BV x_decl=v5454; (void)x_decl;
const BV v5455=x_c; (void)v5455;
const BV v5456=x_c; (void)v5456;
const BV v5457=x_decl; (void)v5457;
const BV v5458=b_num("2"); (void)v5458;
const BV v5459=f_child(v5456, v5457, v5458); (void)v5459;
const BV v5460=x_field; (void)v5460;
const BV v5461=f_findItem(v5455, v5459, v5460); (void)v5461;
BV x_item=v5461; (void)x_item;
const BV v5462=x_item; (void)v5462;
const BV v5463=b_num("0"); (void)v5463;
const BV v5464=bb(b_cmp(v5462,v5463)==0); (void)v5464;
if(v5464.i){
const BV v5465=x_c; (void)v5465;
const BV v5466=bt("enum "); (void)v5466;
const BV v5467=x_name; (void)v5467;
const BV v5468=b_concat(v5466,v5467); (void)v5468;
const BV v5469=bt(" has no variant "); (void)v5469;
const BV v5470=b_concat(v5468,v5469); (void)v5470;
const BV v5471=x_field; (void)v5471;
const BV v5472=b_concat(v5470,v5471); (void)v5472;
const BV v5473=f_reject(v5465, v5472); (void)v5473;
return v5473;
}
const BV v5474=x_c; (void)v5474;
const BV v5475=x_item; (void)v5475;
const BV v5476=b_num("2"); (void)v5476;
const BV v5477=f_child(v5474, v5475, v5476); (void)v5477;
BV x_payload=v5477; (void)x_payload;
const BV v5478=x_c; (void)v5478;
const BV v5479=x_payload; (void)v5479;
const BV v5480=f_arity(v5478, v5479); (void)v5480;
BV x_count=v5480; (void)x_count;
const BV v5481=x_args; (void)v5481;
const BV v5482=b_num("0"); (void)v5482;
const BV v5483=bb(b_cmp(v5481,v5482)==0); (void)v5483;
BV v5484=v5483;
if(v5483.i){
const BV v5485=x_count; (void)v5485;
const BV v5486=b_num("0"); (void)v5486;
const BV v5487=bb(b_cmp(v5485,v5486)>0); (void)v5487;
v5484=v5487;}
const BV v5488=v5484; (void)v5488;
if(v5488.i){
const BV v5489=x_c; (void)v5489;
const BV v5490=bt("enum variant "); (void)v5490;
const BV v5491=x_name; (void)v5491;
const BV v5492=b_concat(v5490,v5491); (void)v5492;
const BV v5493=bt("."); (void)v5493;
const BV v5494=b_concat(v5492,v5493); (void)v5494;
const BV v5495=x_field; (void)v5495;
const BV v5496=b_concat(v5494,v5495); (void)v5496;
const BV v5497=bt(" requires constructor arguments"); (void)v5497;
const BV v5498=b_concat(v5496,v5497); (void)v5498;
const BV v5499=f_reject(v5489, v5498); (void)v5499;
return v5499;
}
const BV v5500=x_count; (void)v5500;
const BV v5501=x_c; (void)v5501;
const BV v5502=x_args; (void)v5502;
const BV v5503=f_arity(v5501, v5502); (void)v5503;
const BV v5504=bb(b_cmp(v5500,v5503)!=0); (void)v5504;
if(v5504.i){
const BV v5505=x_c; (void)v5505;
const BV v5506=bt("enum variant "); (void)v5506;
const BV v5507=x_name; (void)v5507;
const BV v5508=b_concat(v5506,v5507); (void)v5508;
const BV v5509=bt("."); (void)v5509;
const BV v5510=b_concat(v5508,v5509); (void)v5510;
const BV v5511=x_field; (void)v5511;
const BV v5512=b_concat(v5510,v5511); (void)v5512;
const BV v5513=bt(" expects "); (void)v5513;
const BV v5514=b_concat(v5512,v5513); (void)v5514;
const BV v5515=x_count; (void)v5515;
const BV v5516=b_int_to_text(v5515); (void)v5516;
const BV v5517=b_concat(v5514,v5516); (void)v5517;
const BV v5518=bt(" arguments"); (void)v5518;
const BV v5519=b_concat(v5517,v5518); (void)v5519;
const BV v5520=f_reject(v5505, v5519); (void)v5520;
return v5520;
}
const BV v5521=x_c; (void)v5521;
const BV v5522=x_decl; (void)v5522;
const BV v5523=bt(""); (void)v5523;
const BV v5524=f_specialize(v5521, v5522, v5523); (void)v5524;
BV x_mapping=v5524; (void)x_mapping;
const BV v5526=b_num("0"); (void)v5526;
const BV v5527=x_count; (void)v5527;
for(int v5525=v5526.i;v5525<v5527.i;v5525++){
BV x_i=bi(v5525); (void)x_i;
const BV v5528=x_c; (void)v5528;
const BV v5529=x_c; (void)v5529;
const BV v5530=x_args; (void)v5530;
const BV v5531=x_i; (void)v5531;
const BV v5532=f_child(v5529, v5530, v5531); (void)v5532;
const BV v5533=bt(""); (void)v5533;
const BV v5534=f_inferNode(v5528, v5532, v5533); (void)v5534;
BV x_got=v5534; (void)x_got;
const BV v5535=x_c; (void)v5535;
const BV v5536=x_c; (void)v5536;
const BV v5537=x_payload; (void)v5537;
const BV v5538=x_i; (void)v5538;
const BV v5539=f_typeAt(v5536, v5537, v5538); (void)v5539;
const BV v5540=x_got; (void)v5540;
const BV v5541=x_c; (void)v5541;
const BV v5542=x_decl; (void)v5542;
const BV v5543=b_num("3"); (void)v5543;
const BV v5544=f_child(v5541, v5542, v5543); (void)v5544;
const BV v5545=x_mapping; (void)v5545;
const BV v5546=f_unify(v5535, v5539, v5540, v5544, v5545); (void)v5546;
}
const BV v5547=x_c; (void)v5547;
const BV v5548=x_decl; (void)v5548;
const BV v5549=x_mapping; (void)v5549;
const BV v5550=x_args; (void)v5550;
const BV v5551=b_num("0"); (void)v5551;
const BV v5552=bb(b_cmp(v5550,v5551)==0); (void)v5552;
const BV v5553=f_constructed(v5547, v5548, v5549, v5552); (void)v5553;
return v5553;
return bi(0);}
BV f_precedes(BV x_left, BV x_right){
(void)x_left;
(void)x_right;
const BV v5555=b_num("0"); (void)v5555;
const BV v5556=x_left; (void)v5556;
const BV v5557=b_text_len(v5556); (void)v5557;
for(int v5554=v5555.i;v5554<v5557.i;v5554++){
BV x_i=bi(v5554); (void)x_i;
const BV v5558=x_i; (void)v5558;
const BV v5559=x_right; (void)v5559;
const BV v5560=b_text_len(v5559); (void)v5560;
const BV v5561=bb(b_cmp(v5558,v5560)>=0); (void)v5561;
if(v5561.i){
const BV v5562=bb(0); (void)v5562;
return v5562;
}
const BV v5563=x_left; (void)v5563;
const BV v5564=x_i; (void)v5564;
const BV v5565=b_text_byte_at(v5563, v5564); (void)v5565;
BV x_a=v5565; (void)x_a;
const BV v5566=x_right; (void)v5566;
const BV v5567=x_i; (void)v5567;
const BV v5568=b_text_byte_at(v5566, v5567); (void)v5568;
BV x_b=v5568; (void)x_b;
const BV v5569=x_a; (void)v5569;
const BV v5570=x_b; (void)v5570;
const BV v5571=bb(b_cmp(v5569,v5570)!=0); (void)v5571;
if(v5571.i){
const BV v5572=x_a; (void)v5572;
const BV v5573=x_b; (void)v5573;
const BV v5574=bb(b_cmp(v5572,v5573)<0); (void)v5574;
return v5574;
}
}
const BV v5575=x_left; (void)v5575;
const BV v5576=b_text_len(v5575); (void)v5576;
const BV v5577=x_right; (void)v5577;
const BV v5578=b_text_len(v5577); (void)v5578;
const BV v5579=bb(b_cmp(v5576,v5578)<0); (void)v5579;
return v5579;
return bi(0);}
BV f_unmatchedNames(BV x_c, BV x_items, BV x_field, BV x_other, BV x_otherField){
(void)x_c;
(void)x_items;
(void)x_field;
(void)x_other;
(void)x_otherField;
const BV v5580=b_map(); (void)v5580;
const BV v5581=b_num("0"); (void)v5581;
const BV v5582=bt(""); (void)v5582;
b_put(v5580,v5581,v5582);
BV x_names=v5580; (void)x_names;
const BV v5583=b_num("0"); (void)v5583;
BV x_size=v5583; (void)x_size;
const BV v5584=x_c; (void)v5584;
const BV v5585=x_items; (void)v5585;
const BV v5586=b_num("0"); (void)v5586;
const BV v5587=f_child(v5584, v5585, v5586); (void)v5587;
BV x_k=v5587; (void)x_k;
for(;;){
const BV v5588=x_k; (void)v5588;
const BV v5589=b_num("0"); (void)v5589;
const BV v5590=bb(b_cmp(v5588,v5589)!=0); (void)v5590;
if(!v5590.i)break;
const BV v5591=x_c; (void)v5591;
const BV v5592=x_k; (void)v5592;
const BV v5593=x_field; (void)v5593;
const BV v5594=f_atom(v5591, v5592, v5593); (void)v5594;
BV x_name=v5594; (void)x_name;
const BV v5595=x_c; (void)v5595;
const BV v5596=x_other; (void)v5596;
const BV v5597=b_num("0"); (void)v5597;
const BV v5598=f_child(v5595, v5596, v5597); (void)v5598;
BV x_j=v5598; (void)x_j;
for(;;){
const BV v5599=x_j; (void)v5599;
const BV v5600=b_num("0"); (void)v5600;
const BV v5601=bb(b_cmp(v5599,v5600)!=0); (void)v5601;
BV v5602=v5601;
if(v5601.i){
const BV v5603=x_c; (void)v5603;
const BV v5604=x_j; (void)v5604;
const BV v5605=x_otherField; (void)v5605;
const BV v5606=f_atom(v5603, v5604, v5605); (void)v5606;
const BV v5607=x_name; (void)v5607;
const BV v5608=bb(b_cmp(v5606,v5607)!=0); (void)v5608;
v5602=v5608;}
const BV v5609=v5602; (void)v5609;
if(!v5609.i)break;
const BV v5610=x_c; (void)v5610;
const BV v5611=x_j; (void)v5611;
const BV v5612=f_sibling(v5610, v5611); (void)v5612;
x_j=v5612;
}
const BV v5613=x_j; (void)v5613;
const BV v5614=b_num("0"); (void)v5614;
const BV v5615=bb(b_cmp(v5613,v5614)==0); (void)v5615;
if(v5615.i){
const BV v5616=x_size; (void)v5616;
BV x_i=v5616; (void)x_i;
for(;;){
const BV v5617=x_i; (void)v5617;
const BV v5618=b_num("0"); (void)v5618;
const BV v5619=bb(b_cmp(v5617,v5618)>0); (void)v5619;
if(!v5619.i)break;
const BV v5620=x_name; (void)v5620;
const BV v5621=x_names; (void)v5621;
const BV v5622=x_i; (void)v5622;
const BV v5623=b_at(v5621,v5622); (void)v5623;
const BV v5624=f_precedes(v5620, v5623); (void)v5624;
const BV v5625=bb(!v5624.i); (void)v5625;
if(v5625.i){
break;
}
const BV v5626=x_names; (void)v5626;
const BV v5627=x_i; (void)v5627;
const BV v5628=b_num("1"); (void)v5628;
const BV v5629=bi((int32_t)((uint32_t)v5627.i+(uint32_t)v5628.i)); (void)v5629;
const BV v5630=x_names; (void)v5630;
const BV v5631=x_i; (void)v5631;
const BV v5632=b_at(v5630,v5631); (void)v5632;
b_put(v5626,v5629,v5632);
const BV v5633=x_i; (void)v5633;
const BV v5634=b_num("1"); (void)v5634;
const BV v5635=bi((int32_t)((uint32_t)v5633.i-(uint32_t)v5634.i)); (void)v5635;
x_i=v5635;
}
const BV v5636=x_names; (void)v5636;
const BV v5637=x_i; (void)v5637;
const BV v5638=b_num("1"); (void)v5638;
const BV v5639=bi((int32_t)((uint32_t)v5637.i+(uint32_t)v5638.i)); (void)v5639;
const BV v5640=x_name; (void)v5640;
b_put(v5636,v5639,v5640);
const BV v5641=x_size; (void)v5641;
const BV v5642=b_num("1"); (void)v5642;
const BV v5643=bi((int32_t)((uint32_t)v5641.i+(uint32_t)v5642.i)); (void)v5643;
x_size=v5643;
}
const BV v5644=x_c; (void)v5644;
const BV v5645=x_k; (void)v5645;
const BV v5646=f_sibling(v5644, v5645); (void)v5646;
x_k=v5646;
}
const BV v5647=bt(""); (void)v5647;
BV x_result=v5647; (void)x_result;
const BV v5649=b_num("0"); (void)v5649;
const BV v5650=x_size; (void)v5650;
for(int v5648=v5649.i;v5648<v5650.i;v5648++){
BV x_i=bi(v5648); (void)x_i;
const BV v5651=x_result; (void)v5651;
const BV v5652=bt("'"); (void)v5652;
const BV v5653=x_names; (void)v5653;
const BV v5654=x_i; (void)v5654;
const BV v5655=b_num("1"); (void)v5655;
const BV v5656=bi((int32_t)((uint32_t)v5654.i+(uint32_t)v5655.i)); (void)v5656;
const BV v5657=b_at(v5653,v5656); (void)v5657;
const BV v5658=b_concat(v5652,v5657); (void)v5658;
const BV v5659=bt("'"); (void)v5659;
const BV v5660=b_concat(v5658,v5659); (void)v5660;
const BV v5661=f_appendType(v5651, v5660); (void)v5661;
x_result=v5661;
}
const BV v5662=x_result; (void)v5662;
return v5662;
return bi(0);}
BV f_recordType(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v5663=x_c; (void)v5663;
const BV v5664=x_n; (void)v5664;
const BV v5665=b_num("1"); (void)v5665;
const BV v5666=f_atom(v5663, v5664, v5665); (void)v5666;
BV x_name=v5666; (void)x_name;
const BV v5667=x_c; (void)v5667;
const BV v5668=bt("record:"); (void)v5668;
const BV v5669=x_name; (void)v5669;
const BV v5670=b_concat(v5668,v5669); (void)v5670;
const BV v5671=f_number(v5667, v5670); (void)v5671;
BV x_decl=v5671; (void)x_decl;
const BV v5672=x_decl; (void)v5672;
const BV v5673=b_num("0"); (void)v5673;
const BV v5674=bb(b_cmp(v5672,v5673)==0); (void)v5674;
if(v5674.i){
const BV v5675=x_c; (void)v5675;
const BV v5676=bt("unknown record "); (void)v5676;
const BV v5677=x_name; (void)v5677;
const BV v5678=b_concat(v5676,v5677); (void)v5678;
const BV v5679=f_reject(v5675, v5678); (void)v5679;
return v5679;
}
const BV v5680=x_c; (void)v5680;
const BV v5681=x_decl; (void)v5681;
const BV v5682=b_num("2"); (void)v5682;
const BV v5683=f_child(v5680, v5681, v5682); (void)v5683;
BV x_members=v5683; (void)x_members;
const BV v5684=x_c; (void)v5684;
const BV v5685=x_n; (void)v5685;
const BV v5686=b_num("2"); (void)v5686;
const BV v5687=f_child(v5684, v5685, v5686); (void)v5687;
BV x_entries=v5687; (void)x_entries;
const BV v5688=b_map(); (void)v5688;
const BV v5689=bt(""); (void)v5689;
const BV v5690=bb(0); (void)v5690;
b_put(v5688,v5689,v5690);
BV x_seen=v5688; (void)x_seen;
const BV v5691=x_c; (void)v5691;
const BV v5692=x_decl; (void)v5692;
const BV v5693=bt(""); (void)v5693;
const BV v5694=f_specialize(v5691, v5692, v5693); (void)v5694;
BV x_mapping=v5694; (void)x_mapping;
const BV v5695=x_c; (void)v5695;
const BV v5696=x_entries; (void)v5696;
const BV v5697=b_num("0"); (void)v5697;
const BV v5698=f_child(v5695, v5696, v5697); (void)v5698;
BV x_k=v5698; (void)x_k;
for(;;){
const BV v5699=x_k; (void)v5699;
const BV v5700=b_num("0"); (void)v5700;
const BV v5701=bb(b_cmp(v5699,v5700)!=0); (void)v5701;
if(!v5701.i)break;
const BV v5702=x_c; (void)v5702;
const BV v5703=x_k; (void)v5703;
const BV v5704=b_num("0"); (void)v5704;
const BV v5705=f_atom(v5702, v5703, v5704); (void)v5705;
BV x_field=v5705; (void)x_field;
const BV v5706=x_seen; (void)v5706;
const BV v5707=x_field; (void)v5707;
const BV v5708=b_map_contains(v5706, v5707); (void)v5708;
if(v5708.i){
const BV v5709=x_c; (void)v5709;
const BV v5710=bt("duplicate field in "); (void)v5710;
const BV v5711=x_name; (void)v5711;
const BV v5712=b_concat(v5710,v5711); (void)v5712;
const BV v5713=bt(" literal"); (void)v5713;
const BV v5714=b_concat(v5712,v5713); (void)v5714;
const BV v5715=f_reject(v5709, v5714); (void)v5715;
return v5715;
}
const BV v5716=x_seen; (void)v5716;
const BV v5717=x_field; (void)v5717;
const BV v5718=bb(1); (void)v5718;
b_put(v5716,v5717,v5718);
const BV v5719=x_c; (void)v5719;
const BV v5720=x_k; (void)v5720;
const BV v5721=f_sibling(v5719, v5720); (void)v5721;
x_k=v5721;
}
const BV v5722=x_c; (void)v5722;
const BV v5723=x_members; (void)v5723;
const BV v5724=b_num("1"); (void)v5724;
const BV v5725=x_entries; (void)v5725;
const BV v5726=b_num("0"); (void)v5726;
const BV v5727=f_unmatchedNames(v5722, v5723, v5724, v5725, v5726); (void)v5727;
BV x_missing=v5727; (void)x_missing;
const BV v5728=x_missing; (void)v5728;
const BV v5729=bt(""); (void)v5729;
const BV v5730=bb(b_cmp(v5728,v5729)!=0); (void)v5730;
if(v5730.i){
const BV v5731=x_c; (void)v5731;
const BV v5732=bt("invalid fields for "); (void)v5732;
const BV v5733=x_name; (void)v5733;
const BV v5734=b_concat(v5732,v5733); (void)v5734;
const BV v5735=bt(": missing ["); (void)v5735;
const BV v5736=b_concat(v5734,v5735); (void)v5736;
const BV v5737=x_missing; (void)v5737;
const BV v5738=b_concat(v5736,v5737); (void)v5738;
const BV v5739=bt("]"); (void)v5739;
const BV v5740=b_concat(v5738,v5739); (void)v5740;
const BV v5741=f_reject(v5731, v5740); (void)v5741;
return v5741;
}
const BV v5742=x_c; (void)v5742;
const BV v5743=x_entries; (void)v5743;
const BV v5744=b_num("0"); (void)v5744;
const BV v5745=x_members; (void)v5745;
const BV v5746=b_num("1"); (void)v5746;
const BV v5747=f_unmatchedNames(v5742, v5743, v5744, v5745, v5746); (void)v5747;
BV x_extra=v5747; (void)x_extra;
const BV v5748=x_extra; (void)v5748;
const BV v5749=bt(""); (void)v5749;
const BV v5750=bb(b_cmp(v5748,v5749)!=0); (void)v5750;
if(v5750.i){
const BV v5751=x_c; (void)v5751;
const BV v5752=bt("invalid fields for "); (void)v5752;
const BV v5753=x_name; (void)v5753;
const BV v5754=b_concat(v5752,v5753); (void)v5754;
const BV v5755=bt(": unknown ["); (void)v5755;
const BV v5756=b_concat(v5754,v5755); (void)v5756;
const BV v5757=x_extra; (void)v5757;
const BV v5758=b_concat(v5756,v5757); (void)v5758;
const BV v5759=bt("]"); (void)v5759;
const BV v5760=b_concat(v5758,v5759); (void)v5760;
const BV v5761=f_reject(v5751, v5760); (void)v5761;
return v5761;
}
const BV v5762=x_c; (void)v5762;
const BV v5763=x_entries; (void)v5763;
const BV v5764=b_num("0"); (void)v5764;
const BV v5765=f_child(v5762, v5763, v5764); (void)v5765;
x_k=v5765;
for(;;){
const BV v5766=x_k; (void)v5766;
const BV v5767=b_num("0"); (void)v5767;
const BV v5768=bb(b_cmp(v5766,v5767)!=0); (void)v5768;
if(!v5768.i)break;
const BV v5769=x_c; (void)v5769;
const BV v5770=x_members; (void)v5770;
const BV v5771=x_c; (void)v5771;
const BV v5772=x_k; (void)v5772;
const BV v5773=b_num("0"); (void)v5773;
const BV v5774=f_atom(v5771, v5772, v5773); (void)v5774;
const BV v5775=f_findItem(v5769, v5770, v5774); (void)v5775;
BV x_m=v5775; (void)x_m;
const BV v5776=x_c; (void)v5776;
const BV v5777=x_m; (void)v5777;
const BV v5778=b_num("2"); (void)v5778;
const BV v5779=f_typeAt(v5776, v5777, v5778); (void)v5779;
BV x_want=v5779; (void)x_want;
const BV v5780=x_c; (void)v5780;
const BV v5781=x_c; (void)v5781;
const BV v5782=x_k; (void)v5782;
const BV v5783=b_num("1"); (void)v5783;
const BV v5784=f_child(v5781, v5782, v5783); (void)v5784;
const BV v5785=x_want; (void)v5785;
const BV v5786=x_mapping; (void)v5786;
const BV v5787=f_subst(v5785, v5786); (void)v5787;
const BV v5788=f_inferNode(v5780, v5784, v5787); (void)v5788;
BV x_got=v5788; (void)x_got;
const BV v5789=x_c; (void)v5789;
const BV v5790=x_want; (void)v5790;
const BV v5791=x_got; (void)v5791;
const BV v5792=x_c; (void)v5792;
const BV v5793=x_decl; (void)v5793;
const BV v5794=b_num("3"); (void)v5794;
const BV v5795=f_child(v5792, v5793, v5794); (void)v5795;
const BV v5796=x_mapping; (void)v5796;
const BV v5797=f_unify(v5789, v5790, v5791, v5795, v5796); (void)v5797;
const BV v5798=x_c; (void)v5798;
const BV v5799=x_k; (void)v5799;
const BV v5800=f_sibling(v5798, v5799); (void)v5800;
x_k=v5800;
}
const BV v5801=x_c; (void)v5801;
const BV v5802=x_decl; (void)v5802;
const BV v5803=x_mapping; (void)v5803;
const BV v5804=bb(0); (void)v5804;
const BV v5805=f_constructed(v5801, v5802, v5803, v5804); (void)v5805;
return v5805;
return bi(0);}
BV f_inferNode(BV x_c, BV x_n, BV x_expected){
(void)x_c;
(void)x_n;
(void)x_expected;
const BV v5806=x_c; (void)v5806;
const BV v5807=x_n; (void)v5807;
const BV v5808=x_expected; (void)v5808;
const BV v5809=f_inferInner(v5806, v5807, v5808); (void)v5809;
BV x_ty=v5809; (void)x_ty;
const BV v5810=x_c; (void)v5810;
const BV v5811=bt("ty"); (void)v5811;
const BV v5812=x_n; (void)v5812;
const BV v5813=b_int_to_text(v5812); (void)v5813;
const BV v5814=b_concat(v5811,v5813); (void)v5814;
const BV v5815=x_ty; (void)v5815;
const BV v5816=f_save(v5810, v5814, v5815); (void)v5816;
const BV v5817=x_ty; (void)v5817;
return v5817;
return bi(0);}
BV f_inferInner(BV x_c, BV x_n, BV x_expected){
(void)x_c;
(void)x_n;
(void)x_expected;
const BV v5818=x_c; (void)v5818;
const BV v5819=b_field(v5818,3); (void)v5819;
const BV v5820=bt("!"); (void)v5820;
const BV v5821=b_at(v5819,v5820); (void)v5821;
const BV v5822=bt(""); (void)v5822;
const BV v5823=bb(b_cmp(v5821,v5822)!=0); (void)v5823;
if(v5823.i){
const BV v5824=bt("Any"); (void)v5824;
return v5824;
}
const BV v5825=x_n; (void)v5825;
const BV v5826=b_num("0"); (void)v5826;
const BV v5827=bb(b_cmp(v5825,v5826)==0); (void)v5827;
BV v5828=v5827;
if(!v5827.i){
const BV v5829=x_c; (void)v5829;
const BV v5830=b_field(v5829,0); (void)v5830;
const BV v5831=x_n; (void)v5831;
const BV v5832=b_at(v5830,v5831); (void)v5832;
const BV v5833=bt("~"); (void)v5833;
const BV v5834=bb(b_cmp(v5832,v5833)==0); (void)v5834;
v5828=v5834;}
const BV v5835=v5828; (void)v5835;
if(v5835.i){
const BV v5836=bt("Unit"); (void)v5836;
return v5836;
}
const BV v5837=x_c; (void)v5837;
const BV v5838=x_n; (void)v5838;
const BV v5839=f_tag(v5837, v5838); (void)v5839;
BV x_kind=v5839; (void)x_kind;
const BV v5840=x_c; (void)v5840;
const BV v5841=x_n; (void)v5841;
const BV v5842=b_num("1"); (void)v5842;
const BV v5843=f_child(v5840, v5841, v5842); (void)v5843;
BV x_a=v5843; (void)x_a;
const BV v5844=x_c; (void)v5844;
const BV v5845=x_n; (void)v5845;
const BV v5846=b_num("2"); (void)v5846;
const BV v5847=f_child(v5844, v5845, v5846); (void)v5847;
BV x_b=v5847; (void)x_b;
const BV v5848=x_c; (void)v5848;
const BV v5849=b_field(v5848,0); (void)v5849;
const BV v5850=x_a; (void)v5850;
const BV v5851=b_at(v5849,v5850); (void)v5851;
BV x_word=v5851; (void)x_word;
const BV v5852=x_kind; (void)v5852;
const BV v5853=bt("IntLiteral"); (void)v5853;
const BV v5854=bb(b_cmp(v5852,v5853)==0); (void)v5854;
if(v5854.i){
const BV v5855=bt("Int32"); (void)v5855;
return v5855;
}
const BV v5856=x_kind; (void)v5856;
const BV v5857=bt("FloatLiteral"); (void)v5857;
const BV v5858=bb(b_cmp(v5856,v5857)==0); (void)v5858;
if(v5858.i){
const BV v5859=bt("Float64"); (void)v5859;
return v5859;
}
const BV v5860=x_kind; (void)v5860;
const BV v5861=bt("CharLiteral"); (void)v5861;
const BV v5862=bb(b_cmp(v5860,v5861)==0); (void)v5862;
if(v5862.i){
const BV v5863=bt("Char"); (void)v5863;
return v5863;
}
const BV v5864=x_kind; (void)v5864;
const BV v5865=bt("StringLiteral"); (void)v5865;
const BV v5866=bb(b_cmp(v5864,v5865)==0); (void)v5866;
if(v5866.i){
const BV v5867=bt("Text"); (void)v5867;
return v5867;
}
const BV v5868=x_kind; (void)v5868;
const BV v5869=bt("BoolLiteral"); (void)v5869;
const BV v5870=bb(b_cmp(v5868,v5869)==0); (void)v5870;
if(v5870.i){
const BV v5871=bt("Bool"); (void)v5871;
return v5871;
}
const BV v5872=x_kind; (void)v5872;
const BV v5873=bt("NameExpr"); (void)v5873;
const BV v5874=bb(b_cmp(v5872,v5873)==0); (void)v5874;
if(v5874.i){
const BV v5875=x_c; (void)v5875;
const BV v5876=x_word; (void)v5876;
const BV v5877=f_lookup(v5875, v5876); (void)v5877;
BV x_key=v5877; (void)x_key;
const BV v5878=x_key; (void)v5878;
const BV v5879=bt(""); (void)v5879;
const BV v5880=bb(b_cmp(v5878,v5879)==0); (void)v5880;
if(v5880.i){
const BV v5881=x_c; (void)v5881;
const BV v5882=bt("unknown binding "); (void)v5882;
const BV v5883=x_word; (void)v5883;
const BV v5884=b_concat(v5882,v5883); (void)v5884;
const BV v5885=f_reject(v5881, v5884); (void)v5885;
return v5885;
}
const BV v5886=x_c; (void)v5886;
const BV v5887=bt("moved"); (void)v5887;
const BV v5888=x_key; (void)v5888;
const BV v5889=b_concat(v5887,v5888); (void)v5889;
const BV v5890=f_number(v5886, v5889); (void)v5890;
const BV v5891=b_num("0"); (void)v5891;
const BV v5892=bb(b_cmp(v5890,v5891)!=0); (void)v5892;
if(v5892.i){
const BV v5893=x_c; (void)v5893;
const BV v5894=bt("use of moved binding "); (void)v5894;
const BV v5895=x_word; (void)v5895;
const BV v5896=b_concat(v5894,v5895); (void)v5896;
const BV v5897=f_reject(v5893, v5896); (void)v5897;
return v5897;
}
const BV v5898=x_c; (void)v5898;
const BV v5899=x_key; (void)v5899;
const BV v5900=f_fact(v5898, v5899); (void)v5900;
return v5900;
}
const BV v5901=x_kind; (void)v5901;
const BV v5902=bt("BinaryExpr"); (void)v5902;
const BV v5903=bb(b_cmp(v5901,v5902)==0); (void)v5903;
if(v5903.i){
const BV v5904=x_c; (void)v5904;
const BV v5905=x_n; (void)v5905;
const BV v5906=f_binaryType(v5904, v5905); (void)v5906;
return v5906;
}
const BV v5907=x_kind; (void)v5907;
const BV v5908=bt("FieldExpr"); (void)v5908;
const BV v5909=bb(b_cmp(v5907,v5908)==0); (void)v5909;
if(v5909.i){
const BV v5910=x_c; (void)v5910;
const BV v5911=x_n; (void)v5911;
const BV v5912=f_memberType(v5910, v5911); (void)v5912;
return v5912;
}
const BV v5913=x_kind; (void)v5913;
const BV v5914=bt("IndexExpr"); (void)v5914;
const BV v5915=bb(b_cmp(v5913,v5914)==0); (void)v5915;
if(v5915.i){
const BV v5916=x_c; (void)v5916;
const BV v5917=x_n; (void)v5917;
const BV v5918=f_indexType(v5916, v5917); (void)v5918;
return v5918;
}
const BV v5919=x_kind; (void)v5919;
const BV v5920=bt("RecordLiteral"); (void)v5920;
const BV v5921=bb(b_cmp(v5919,v5920)==0); (void)v5921;
if(v5921.i){
const BV v5922=x_c; (void)v5922;
const BV v5923=x_n; (void)v5923;
const BV v5924=f_recordType(v5922, v5923); (void)v5924;
return v5924;
}
const BV v5925=x_kind; (void)v5925;
const BV v5926=bt("CallExpr"); (void)v5926;
const BV v5927=bb(b_cmp(v5925,v5926)==0); (void)v5927;
if(v5927.i){
const BV v5928=x_c; (void)v5928;
const BV v5929=x_a; (void)v5929;
const BV v5930=x_b; (void)v5930;
const BV v5931=f_callType(v5928, v5929, v5930); (void)v5931;
return v5931;
}
const BV v5932=x_kind; (void)v5932;
const BV v5933=bt("MatchExpr"); (void)v5933;
const BV v5934=bb(b_cmp(v5932,v5933)==0); (void)v5934;
if(v5934.i){
const BV v5935=x_c; (void)v5935;
const BV v5936=x_n; (void)v5936;
const BV v5937=bb(1); (void)v5937;
const BV v5938=f_checkMatch(v5935, v5936, v5937); (void)v5938;
return v5938;
}
const BV v5939=x_kind; (void)v5939;
const BV v5940=bt("LambdaExpr"); (void)v5940;
const BV v5941=bb(b_cmp(v5939,v5940)==0); (void)v5941;
BV v5942=v5941;
if(!v5941.i){
const BV v5943=x_kind; (void)v5943;
const BV v5944=bt("AsyncExpr"); (void)v5944;
const BV v5945=bb(b_cmp(v5943,v5944)==0); (void)v5945;
v5942=v5945;}
const BV v5946=v5942; (void)v5946;
if(v5946.i){
const BV v5947=x_c; (void)v5947;
const BV v5948=x_n; (void)v5948;
const BV v5949=x_expected; (void)v5949;
const BV v5950=f_closureType(v5947, v5948, v5949); (void)v5950;
return v5950;
}
const BV v5951=x_kind; (void)v5951;
const BV v5952=bt("IfExpr"); (void)v5952;
const BV v5953=bb(b_cmp(v5951,v5952)==0); (void)v5953;
if(v5953.i){
const BV v5954=x_c; (void)v5954;
const BV v5955=bt("Bool"); (void)v5955;
const BV v5956=x_c; (void)v5956;
const BV v5957=x_a; (void)v5957;
const BV v5958=bt(""); (void)v5958;
const BV v5959=f_inferNode(v5956, v5957, v5958); (void)v5959;
const BV v5960=f_requireType(v5954, v5955, v5959); (void)v5960;
const BV v5961=x_c; (void)v5961;
const BV v5962=f_snapshotMoves(v5961); (void)v5962;
BV x_state=v5962; (void)x_state;
const BV v5963=x_c; (void)v5963;
const BV v5964=x_b; (void)v5964;
const BV v5965=x_expected; (void)v5965;
const BV v5966=f_inferNode(v5963, v5964, v5965); (void)v5966;
BV x_yes=v5966; (void)x_yes;
const BV v5967=x_c; (void)v5967;
const BV v5968=x_state; (void)v5968;
const BV v5969=f_parkMoves(v5967, v5968); (void)v5969;
const BV v5970=x_c; (void)v5970;
const BV v5971=x_c; (void)v5971;
const BV v5972=x_n; (void)v5972;
const BV v5973=b_num("3"); (void)v5973;
const BV v5974=f_child(v5971, v5972, v5973); (void)v5974;
const BV v5975=x_expected; (void)v5975;
const BV v5976=f_inferNode(v5970, v5974, v5975); (void)v5976;
BV x_no=v5976; (void)x_no;
const BV v5977=x_c; (void)v5977;
const BV v5978=x_state; (void)v5978;
const BV v5979=f_parkMoves(v5977, v5978); (void)v5979;
const BV v5980=x_c; (void)v5980;
const BV v5981=x_state; (void)v5981;
const BV v5982=f_joinMoves(v5980, v5981); (void)v5982;
const BV v5983=x_c; (void)v5983;
const BV v5984=x_yes; (void)v5984;
const BV v5985=x_no; (void)v5985;
const BV v5986=f_requireType(v5983, v5984, v5985); (void)v5986;
const BV v5987=x_yes; (void)v5987;
return v5987;
}
const BV v5988=x_kind; (void)v5988;
const BV v5989=bt("RangeExpr"); (void)v5989;
const BV v5990=bb(b_cmp(v5988,v5989)==0); (void)v5990;
if(v5990.i){
const BV v5991=x_c; (void)v5991;
const BV v5992=bt("Int32"); (void)v5992;
const BV v5993=x_c; (void)v5993;
const BV v5994=x_a; (void)v5994;
const BV v5995=bt(""); (void)v5995;
const BV v5996=f_inferNode(v5993, v5994, v5995); (void)v5996;
const BV v5997=f_requireType(v5991, v5992, v5996); (void)v5997;
const BV v5998=x_c; (void)v5998;
const BV v5999=bt("Int32"); (void)v5999;
const BV v6000=x_c; (void)v6000;
const BV v6001=x_b; (void)v6001;
const BV v6002=bt(""); (void)v6002;
const BV v6003=f_inferNode(v6000, v6001, v6002); (void)v6003;
const BV v6004=f_requireType(v5998, v5999, v6003); (void)v6004;
const BV v6005=bt("Range<Int32>"); (void)v6005;
return v6005;
}
const BV v6006=x_kind; (void)v6006;
const BV v6007=bt("TupleLiteral"); (void)v6007;
const BV v6008=bb(b_cmp(v6006,v6007)==0); (void)v6008;
BV v6009=v6008;
if(!v6008.i){
const BV v6010=x_kind; (void)v6010;
const BV v6011=bt("ArrayLiteral"); (void)v6011;
const BV v6012=bb(b_cmp(v6010,v6011)==0); (void)v6012;
v6009=v6012;}
const BV v6013=v6009; (void)v6013;
BV v6014=v6013;
if(!v6013.i){
const BV v6015=x_kind; (void)v6015;
const BV v6016=bt("MapLiteral"); (void)v6016;
const BV v6017=bb(b_cmp(v6015,v6016)==0); (void)v6017;
v6014=v6017;}
const BV v6018=v6014; (void)v6018;
if(v6018.i){
const BV v6019=bt(""); (void)v6019;
BV x_elements=v6019; (void)x_elements;
const BV v6020=bt(""); (void)v6020;
BV x_keyType=v6020; (void)x_keyType;
const BV v6021=bt(""); (void)v6021;
BV x_itemType=v6021; (void)x_itemType;
const BV v6022=x_c; (void)v6022;
const BV v6023=x_a; (void)v6023;
const BV v6024=b_num("0"); (void)v6024;
const BV v6025=f_child(v6022, v6023, v6024); (void)v6025;
BV x_k=v6025; (void)x_k;
for(;;){
const BV v6026=x_k; (void)v6026;
const BV v6027=b_num("0"); (void)v6027;
const BV v6028=bb(b_cmp(v6026,v6027)!=0); (void)v6028;
BV v6029=v6028;
if(v6028.i){
const BV v6030=x_c; (void)v6030;
const BV v6031=b_field(v6030,3); (void)v6031;
const BV v6032=bt("!"); (void)v6032;
const BV v6033=b_at(v6031,v6032); (void)v6033;
const BV v6034=bt(""); (void)v6034;
const BV v6035=bb(b_cmp(v6033,v6034)==0); (void)v6035;
v6029=v6035;}
const BV v6036=v6029; (void)v6036;
if(!v6036.i)break;
const BV v6037=x_k; (void)v6037;
BV x_value=v6037; (void)x_value;
const BV v6038=x_kind; (void)v6038;
const BV v6039=bt("MapLiteral"); (void)v6039;
const BV v6040=bb(b_cmp(v6038,v6039)==0); (void)v6040;
if(v6040.i){
const BV v6041=x_c; (void)v6041;
const BV v6042=x_c; (void)v6042;
const BV v6043=x_k; (void)v6043;
const BV v6044=b_num("0"); (void)v6044;
const BV v6045=f_child(v6042, v6043, v6044); (void)v6045;
const BV v6046=bt(""); (void)v6046;
const BV v6047=f_inferNode(v6041, v6045, v6046); (void)v6047;
BV x_key=v6047; (void)x_key;
const BV v6048=x_c; (void)v6048;
const BV v6049=x_keyType; (void)v6049;
const BV v6050=x_key; (void)v6050;
const BV v6051=f_requireType(v6048, v6049, v6050); (void)v6051;
const BV v6052=x_keyType; (void)v6052;
const BV v6053=bt(""); (void)v6053;
const BV v6054=bb(b_cmp(v6052,v6053)==0); (void)v6054;
if(v6054.i){
const BV v6055=x_key; (void)v6055;
x_keyType=v6055;
}
const BV v6056=x_c; (void)v6056;
const BV v6057=x_k; (void)v6057;
const BV v6058=b_num("1"); (void)v6058;
const BV v6059=f_child(v6056, v6057, v6058); (void)v6059;
x_value=v6059;
}
const BV v6060=x_c; (void)v6060;
const BV v6061=x_value; (void)v6061;
const BV v6062=bt(""); (void)v6062;
const BV v6063=f_inferNode(v6060, v6061, v6062); (void)v6063;
BV x_item=v6063; (void)x_item;
const BV v6064=x_kind; (void)v6064;
const BV v6065=bt("TupleLiteral"); (void)v6065;
const BV v6066=bb(b_cmp(v6064,v6065)==0); (void)v6066;
if(v6066.i){
const BV v6067=x_elements; (void)v6067;
const BV v6068=x_item; (void)v6068;
const BV v6069=f_appendType(v6067, v6068); (void)v6069;
x_elements=v6069;
}else{
const BV v6070=x_c; (void)v6070;
const BV v6071=x_itemType; (void)v6071;
const BV v6072=x_item; (void)v6072;
const BV v6073=f_requireType(v6070, v6071, v6072); (void)v6073;
const BV v6074=x_itemType; (void)v6074;
const BV v6075=bt(""); (void)v6075;
const BV v6076=bb(b_cmp(v6074,v6075)==0); (void)v6076;
if(v6076.i){
const BV v6077=x_item; (void)v6077;
x_itemType=v6077;
}
}
const BV v6078=x_c; (void)v6078;
const BV v6079=x_k; (void)v6079;
const BV v6080=f_sibling(v6078, v6079); (void)v6080;
x_k=v6080;
}
const BV v6081=x_kind; (void)v6081;
const BV v6082=bt("TupleLiteral"); (void)v6082;
const BV v6083=bb(b_cmp(v6081,v6082)==0); (void)v6083;
if(v6083.i){
const BV v6084=bt("Tuple"); (void)v6084;
const BV v6085=x_elements; (void)v6085;
const BV v6086=f_applied(v6084, v6085); (void)v6086;
return v6086;
}
const BV v6087=x_itemType; (void)v6087;
const BV v6088=bt(""); (void)v6088;
const BV v6089=bb(b_cmp(v6087,v6088)==0); (void)v6089;
if(v6089.i){
const BV v6090=bt("Any"); (void)v6090;
x_itemType=v6090;
const BV v6091=bt("Any"); (void)v6091;
x_keyType=v6091;
}
const BV v6092=x_kind; (void)v6092;
const BV v6093=bt("ArrayLiteral"); (void)v6093;
const BV v6094=bb(b_cmp(v6092,v6093)==0); (void)v6094;
if(v6094.i){
const BV v6095=bt("Array"); (void)v6095;
const BV v6096=x_itemType; (void)v6096;
const BV v6097=f_applied(v6095, v6096); (void)v6097;
return v6097;
}
const BV v6098=bt("Map"); (void)v6098;
const BV v6099=x_keyType; (void)v6099;
const BV v6100=x_itemType; (void)v6100;
const BV v6101=f_appendType(v6099, v6100); (void)v6101;
const BV v6102=f_applied(v6098, v6101); (void)v6102;
return v6102;
}
const BV v6103=x_kind; (void)v6103;
const BV v6104=bt("UnaryExpr"); (void)v6104;
const BV v6105=bb(b_cmp(v6103,v6104)==0); (void)v6105;
if(v6105.i){
const BV v6106=x_c; (void)v6106;
const BV v6107=x_b; (void)v6107;
const BV v6108=bt(""); (void)v6108;
const BV v6109=f_inferNode(v6106, v6107, v6108); (void)v6109;
BV x_t=v6109; (void)x_t;
const BV v6110=x_word; (void)v6110;
const BV v6111=bt("-"); (void)v6111;
const BV v6112=bb(b_cmp(v6110,v6111)==0); (void)v6112;
BV v6113=v6112;
if(v6112.i){
const BV v6114=x_t; (void)v6114;
const BV v6115=bt("Float64"); (void)v6115;
const BV v6116=bb(b_cmp(v6114,v6115)!=0); (void)v6116;
v6113=v6116;}
const BV v6117=v6113; (void)v6117;
BV v6118=v6117;
if(v6117.i){
const BV v6119=x_t; (void)v6119;
const BV v6120=bt("Int32"); (void)v6120;
const BV v6121=bb(b_cmp(v6119,v6120)!=0); (void)v6121;
v6118=v6121;}
const BV v6122=v6118; (void)v6122;
if(v6122.i){
const BV v6123=x_c; (void)v6123;
const BV v6124=bt("unary - expects Int32 or Float64"); (void)v6124;
const BV v6125=f_reject(v6123, v6124); (void)v6125;
return v6125;
}
const BV v6126=x_word; (void)v6126;
const BV v6127=bt("!"); (void)v6127;
const BV v6128=bb(b_cmp(v6126,v6127)==0); (void)v6128;
BV v6129=v6128;
if(v6128.i){
const BV v6130=x_t; (void)v6130;
const BV v6131=bt("Bool"); (void)v6131;
const BV v6132=bb(b_cmp(v6130,v6131)!=0); (void)v6132;
v6129=v6132;}
const BV v6133=v6129; (void)v6133;
if(v6133.i){
const BV v6134=x_c; (void)v6134;
const BV v6135=bt("! expects Bool"); (void)v6135;
const BV v6136=f_reject(v6134, v6135); (void)v6136;
return v6136;
}
const BV v6137=x_t; (void)v6137;
return v6137;
}
const BV v6138=x_kind; (void)v6138;
const BV v6139=bt("ComptimeExpr"); (void)v6139;
const BV v6140=bb(b_cmp(v6138,v6139)==0); (void)v6140;
if(v6140.i){
const BV v6141=x_c; (void)v6141;
const BV v6142=x_a; (void)v6142;
const BV v6143=bt(""); (void)v6143;
const BV v6144=f_checkPure(v6141, v6142, v6143); (void)v6144;
const BV v6145=x_c; (void)v6145;
BV x_isolated=v6145; (void)x_isolated;
const BV v6146=b_num("0"); (void)v6146;
x_isolated=b_with(x_isolated,4,v6146);
const BV v6147=b_num("1"); (void)v6147;
x_isolated=b_with(x_isolated,6,v6147);
const BV v6148=bb(0); (void)v6148;
x_isolated=b_with(x_isolated,8,v6148);
const BV v6149=x_isolated; (void)v6149;
const BV v6150=x_a; (void)v6150;
const BV v6151=bt(""); (void)v6151;
const BV v6152=f_inferNode(v6149, v6150, v6151); (void)v6152;
BV x_scalar=v6152; (void)x_scalar;
const BV v6153=x_scalar; (void)v6153;
const BV v6154=f_ffiType(v6153); (void)v6154;
const BV v6155=bb(!v6154.i); (void)v6155;
BV v6156=v6155;
if(!v6155.i){
const BV v6157=x_scalar; (void)v6157;
const BV v6158=bt("Unit"); (void)v6158;
const BV v6159=bb(b_cmp(v6157,v6158)==0); (void)v6159;
v6156=v6159;}
const BV v6160=v6156; (void)v6160;
BV v6161=v6160;
if(!v6160.i){
const BV v6162=x_scalar; (void)v6162;
const BV v6163=bt("PyValue"); (void)v6163;
const BV v6164=bb(b_cmp(v6162,v6163)==0); (void)v6164;
v6161=v6164;}
const BV v6165=v6161; (void)v6165;
if(v6165.i){
const BV v6166=x_c; (void)v6166;
const BV v6167=bt("comptime result must be a scalar or Text, got "); (void)v6167;
const BV v6168=x_scalar; (void)v6168;
const BV v6169=b_concat(v6167,v6168); (void)v6169;
const BV v6170=f_reject(v6166, v6169); (void)v6170;
return v6170;
}
const BV v6171=x_scalar; (void)v6171;
return v6171;
}
const BV v6172=x_c; (void)v6172;
const BV v6173=x_a; (void)v6173;
const BV v6174=bt(""); (void)v6174;
const BV v6175=f_inferNode(v6172, v6173, v6174); (void)v6175;
BV x_ty=v6175; (void)x_ty;
const BV v6176=x_kind; (void)v6176;
const BV v6177=bt("AwaitExpr"); (void)v6177;
const BV v6178=bb(b_cmp(v6176,v6177)==0); (void)v6178;
if(v6178.i){
const BV v6179=x_c; (void)v6179;
const BV v6180=bt("concurrency"); (void)v6180;
const BV v6181=f_requireEffect(v6179, v6180); (void)v6181;
const BV v6182=x_ty; (void)v6182;
const BV v6183=f_baseType(v6182); (void)v6183;
const BV v6184=bt("Future"); (void)v6184;
const BV v6185=bb(b_cmp(v6183,v6184)!=0); (void)v6185;
if(v6185.i){
const BV v6186=x_c; (void)v6186;
const BV v6187=bt("await expects Future<T>"); (void)v6187;
const BV v6188=f_reject(v6186, v6187); (void)v6188;
return v6188;
}
const BV v6189=x_ty; (void)v6189;
const BV v6190=b_num("0"); (void)v6190;
const BV v6191=f_typeArg(v6189, v6190); (void)v6191;
return v6191;
}
const BV v6192=x_kind; (void)v6192;
const BV v6193=bt("TryExpr"); (void)v6193;
const BV v6194=bb(b_cmp(v6192,v6193)==0); (void)v6194;
if(v6194.i){
const BV v6195=x_ty; (void)v6195;
const BV v6196=f_baseType(v6195); (void)v6196;
const BV v6197=bt("Result"); (void)v6197;
const BV v6198=bb(b_cmp(v6196,v6197)!=0); (void)v6198;
if(v6198.i){
const BV v6199=x_c; (void)v6199;
const BV v6200=bt("\? expects Result<T, E>"); (void)v6200;
const BV v6201=f_reject(v6199, v6200); (void)v6201;
return v6201;
}
const BV v6202=x_c; (void)v6202;
const BV v6203=b_field(v6202,5); (void)v6203;
const BV v6204=f_baseType(v6203); (void)v6204;
const BV v6205=bt("Result"); (void)v6205;
const BV v6206=bb(b_cmp(v6204,v6205)!=0); (void)v6206;
if(v6206.i){
const BV v6207=x_c; (void)v6207;
const BV v6208=bt("\? can only be used in a function returning Result<T, E>"); (void)v6208;
const BV v6209=f_reject(v6207, v6208); (void)v6209;
return v6209;
}
const BV v6210=x_c; (void)v6210;
const BV v6211=x_c; (void)v6211;
const BV v6212=b_field(v6211,5); (void)v6212;
const BV v6213=b_num("1"); (void)v6213;
const BV v6214=f_typeArg(v6212, v6213); (void)v6214;
const BV v6215=x_ty; (void)v6215;
const BV v6216=b_num("1"); (void)v6216;
const BV v6217=f_typeArg(v6215, v6216); (void)v6217;
const BV v6218=f_requireType(v6210, v6214, v6217); (void)v6218;
const BV v6219=x_ty; (void)v6219;
const BV v6220=b_num("0"); (void)v6220;
const BV v6221=f_typeArg(v6219, v6220); (void)v6221;
return v6221;
}
const BV v6222=x_kind; (void)v6222;
const BV v6223=bt("CastExpr"); (void)v6223;
const BV v6224=bb(b_cmp(v6222,v6223)==0); (void)v6224;
if(v6224.i){
const BV v6225=x_c; (void)v6225;
const BV v6226=x_n; (void)v6226;
const BV v6227=b_num("2"); (void)v6227;
const BV v6228=f_typeAt(v6225, v6226, v6227); (void)v6228;
BV x_to=v6228; (void)x_to;
const BV v6229=x_ty; (void)v6229;
const BV v6230=x_to; (void)v6230;
const BV v6231=bb(b_cmp(v6229,v6230)!=0); (void)v6231;
BV v6232=v6231;
if(v6231.i){
const BV v6233=x_ty; (void)v6233;
const BV v6234=bt("Int32"); (void)v6234;
const BV v6235=bb(b_cmp(v6233,v6234)!=0); (void)v6235;
BV v6236=v6235;
if(v6235.i){
const BV v6237=x_ty; (void)v6237;
const BV v6238=bt("Float64"); (void)v6238;
const BV v6239=bb(b_cmp(v6237,v6238)!=0); (void)v6239;
v6236=v6239;}
const BV v6240=v6236; (void)v6240;
BV v6241=v6240;
if(!v6240.i){
const BV v6242=x_to; (void)v6242;
const BV v6243=bt("Int32"); (void)v6243;
const BV v6244=bb(b_cmp(v6242,v6243)!=0); (void)v6244;
BV v6245=v6244;
if(v6244.i){
const BV v6246=x_to; (void)v6246;
const BV v6247=bt("Float64"); (void)v6247;
const BV v6248=bb(b_cmp(v6246,v6247)!=0); (void)v6248;
v6245=v6248;}
const BV v6249=v6245; (void)v6249;
v6241=v6249;}
const BV v6250=v6241; (void)v6250;
v6232=v6250;}
const BV v6251=v6232; (void)v6251;
if(v6251.i){
const BV v6252=x_c; (void)v6252;
const BV v6253=bt("unsupported cast from "); (void)v6253;
const BV v6254=x_ty; (void)v6254;
const BV v6255=b_concat(v6253,v6254); (void)v6255;
const BV v6256=bt(" to "); (void)v6256;
const BV v6257=b_concat(v6255,v6256); (void)v6257;
const BV v6258=x_to; (void)v6258;
const BV v6259=b_concat(v6257,v6258); (void)v6259;
const BV v6260=f_reject(v6252, v6259); (void)v6260;
return v6260;
}
const BV v6261=x_to; (void)v6261;
return v6261;
}
const BV v6262=x_kind; (void)v6262;
const BV v6263=bt("DerefExpr"); (void)v6263;
const BV v6264=bb(b_cmp(v6262,v6263)==0); (void)v6264;
if(v6264.i){
const BV v6265=x_ty; (void)v6265;
const BV v6266=f_isRef(v6265); (void)v6266;
const BV v6267=bb(!v6266.i); (void)v6267;
if(v6267.i){
const BV v6268=x_c; (void)v6268;
const BV v6269=bt("cannot dereference a non-reference value"); (void)v6269;
const BV v6270=f_reject(v6268, v6269); (void)v6270;
return v6270;
}
const BV v6271=x_ty; (void)v6271;
const BV v6272=b_num("0"); (void)v6272;
const BV v6273=f_typeArg(v6271, v6272); (void)v6273;
return v6273;
}
const BV v6274=x_kind; (void)v6274;
const BV v6275=bt("BorrowExpr"); (void)v6275;
const BV v6276=bb(b_cmp(v6274,v6275)==0); (void)v6276;
if(v6276.i){
const BV v6277=x_c; (void)v6277;
const BV v6278=b_field(v6277,0); (void)v6278;
const BV v6279=x_b; (void)v6279;
const BV v6280=b_at(v6278,v6279); (void)v6280;
const BV v6281=bt("true"); (void)v6281;
const BV v6282=bb(b_cmp(v6280,v6281)==0); (void)v6282;
if(v6282.i){
const BV v6283=x_c; (void)v6283;
const BV v6284=x_a; (void)v6284;
const BV v6285=f_rootNode(v6283, v6284); (void)v6285;
BV x_root=v6285; (void)x_root;
const BV v6286=x_c; (void)v6286;
const BV v6287=x_root; (void)v6287;
const BV v6288=f_tag(v6286, v6287); (void)v6288;
const BV v6289=bt("NameExpr"); (void)v6289;
const BV v6290=bb(b_cmp(v6288,v6289)!=0); (void)v6290;
if(v6290.i){
const BV v6291=x_c; (void)v6291;
const BV v6292=bt("cannot mutably borrow a temporary value"); (void)v6292;
const BV v6293=f_reject(v6291, v6292); (void)v6293;
return v6293;
}
const BV v6294=x_c; (void)v6294;
const BV v6295=x_root; (void)v6295;
const BV v6296=b_num("1"); (void)v6296;
const BV v6297=f_atom(v6294, v6295, v6296); (void)v6297;
BV x_name=v6297; (void)x_name;
const BV v6298=x_c; (void)v6298;
const BV v6299=x_name; (void)v6299;
const BV v6300=f_lookup(v6298, v6299); (void)v6300;
BV x_key=v6300; (void)x_key;
const BV v6301=x_c; (void)v6301;
const BV v6302=bt("var"); (void)v6302;
const BV v6303=x_key; (void)v6303;
const BV v6304=b_concat(v6302,v6303); (void)v6304;
const BV v6305=f_number(v6301, v6304); (void)v6305;
const BV v6306=b_num("0"); (void)v6306;
const BV v6307=bb(b_cmp(v6305,v6306)==0); (void)v6307;
BV v6308=v6307;
if(v6307.i){
const BV v6309=x_c; (void)v6309;
const BV v6310=x_key; (void)v6310;
const BV v6311=f_fact(v6309, v6310); (void)v6311;
const BV v6312=f_baseType(v6311); (void)v6312;
const BV v6313=bt("MutRef"); (void)v6313;
const BV v6314=bb(b_cmp(v6312,v6313)!=0); (void)v6314;
v6308=v6314;}
const BV v6315=v6308; (void)v6315;
if(v6315.i){
const BV v6316=x_c; (void)v6316;
const BV v6317=bt("cannot borrow immutable binding "); (void)v6317;
const BV v6318=x_name; (void)v6318;
const BV v6319=b_concat(v6317,v6318); (void)v6319;
const BV v6320=bt(" as mutable"); (void)v6320;
const BV v6321=b_concat(v6319,v6320); (void)v6321;
const BV v6322=f_reject(v6316, v6321); (void)v6322;
return v6322;
}
const BV v6323=bt("MutRef"); (void)v6323;
const BV v6324=x_ty; (void)v6324;
const BV v6325=f_applied(v6323, v6324); (void)v6325;
return v6325;
}
const BV v6326=bt("Ref"); (void)v6326;
const BV v6327=x_ty; (void)v6327;
const BV v6328=f_applied(v6326, v6327); (void)v6328;
return v6328;
}
const BV v6329=x_c; (void)v6329;
const BV v6330=bt("unsupported expression"); (void)v6330;
const BV v6331=f_reject(v6329, v6330); (void)v6331;
return v6331;
return bi(0);}
BV f_ffiType(BV x_t){
(void)x_t;
const BV v6332=x_t; (void)v6332;
const BV v6333=f_unsignedType(v6332); (void)v6333;
BV v6334=v6333;
if(!v6333.i){
const BV v6335=bt(" Int32 Float64 Char Text Unit Bool PyValue "); (void)v6335;
const BV v6336=bt(" "); (void)v6336;
const BV v6337=x_t; (void)v6337;
const BV v6338=b_concat(v6336,v6337); (void)v6338;
const BV v6339=bt(" "); (void)v6339;
const BV v6340=b_concat(v6338,v6339); (void)v6340;
const BV v6341=b_text_contains(v6335, v6340); (void)v6341;
v6334=v6341;}
const BV v6342=v6334; (void)v6342;
return v6342;
return bi(0);}
BV f_marshalable(BV x_t){
(void)x_t;
const BV v6343=x_t; (void)v6343;
const BV v6344=bt("Any"); (void)v6344;
const BV v6345=bb(b_cmp(v6343,v6344)==0); (void)v6345;
BV v6346=v6345;
if(!v6345.i){
const BV v6347=x_t; (void)v6347;
const BV v6348=f_ffiType(v6347); (void)v6348;
v6346=v6348;}
const BV v6349=v6346; (void)v6349;
if(v6349.i){
const BV v6350=bb(1); (void)v6350;
return v6350;
}
const BV v6351=x_t; (void)v6351;
const BV v6352=f_baseType(v6351); (void)v6352;
const BV v6353=bt("Array"); (void)v6353;
const BV v6354=bb(b_cmp(v6352,v6353)==0); (void)v6354;
BV v6355=v6354;
if(v6354.i){
const BV v6356=x_t; (void)v6356;
const BV v6357=f_typeCount(v6356); (void)v6357;
const BV v6358=b_num("1"); (void)v6358;
const BV v6359=bb(b_cmp(v6357,v6358)==0); (void)v6359;
v6355=v6359;}
const BV v6360=v6355; (void)v6360;
if(v6360.i){
const BV v6361=x_t; (void)v6361;
const BV v6362=b_num("0"); (void)v6362;
const BV v6363=f_typeArg(v6361, v6362); (void)v6363;
const BV v6364=f_marshalable(v6363); (void)v6364;
return v6364;
}
const BV v6365=x_t; (void)v6365;
const BV v6366=f_baseType(v6365); (void)v6366;
const BV v6367=bt("Map"); (void)v6367;
const BV v6368=bb(b_cmp(v6366,v6367)==0); (void)v6368;
BV v6369=v6368;
if(v6368.i){
const BV v6370=x_t; (void)v6370;
const BV v6371=f_typeCount(v6370); (void)v6371;
const BV v6372=b_num("2"); (void)v6372;
const BV v6373=bb(b_cmp(v6371,v6372)==0); (void)v6373;
v6369=v6373;}
const BV v6374=v6369; (void)v6374;
if(v6374.i){
const BV v6375=x_t; (void)v6375;
const BV v6376=b_num("0"); (void)v6376;
const BV v6377=f_typeArg(v6375, v6376); (void)v6377;
const BV v6378=f_marshalable(v6377); (void)v6378;
BV v6379=v6378;
if(v6378.i){
const BV v6380=x_t; (void)v6380;
const BV v6381=b_num("1"); (void)v6381;
const BV v6382=f_typeArg(v6380, v6381); (void)v6382;
const BV v6383=f_marshalable(v6382); (void)v6383;
v6379=v6383;}
const BV v6384=v6379; (void)v6384;
return v6384;
}
const BV v6385=bb(0); (void)v6385;
return v6385;
return bi(0);}
BV f_pyArgs(BV x_c, BV x_args){
(void)x_c;
(void)x_args;
const BV v6386=x_c; (void)v6386;
const BV v6387=bt("ffi"); (void)v6387;
const BV v6388=f_requireEffect(v6386, v6387); (void)v6388;
const BV v6389=x_c; (void)v6389;
const BV v6390=x_args; (void)v6390;
const BV v6391=b_num("0"); (void)v6391;
const BV v6392=f_child(v6389, v6390, v6391); (void)v6392;
BV x_arg=v6392; (void)x_arg;
for(;;){
const BV v6393=x_arg; (void)v6393;
const BV v6394=b_num("0"); (void)v6394;
const BV v6395=bb(b_cmp(v6393,v6394)!=0); (void)v6395;
if(!v6395.i)break;
const BV v6396=x_c; (void)v6396;
const BV v6397=x_arg; (void)v6397;
const BV v6398=bt(""); (void)v6398;
const BV v6399=f_inferNode(v6396, v6397, v6398); (void)v6399;
BV x_t=v6399; (void)x_t;
const BV v6400=x_t; (void)v6400;
const BV v6401=f_marshalable(v6400); (void)v6401;
const BV v6402=bb(!v6401.i); (void)v6402;
if(v6402.i){
const BV v6403=x_c; (void)v6403;
const BV v6404=bt("cannot marshal "); (void)v6404;
const BV v6405=x_t; (void)v6405;
const BV v6406=b_concat(v6404,v6405); (void)v6406;
const BV v6407=bt(" to PyValue"); (void)v6407;
const BV v6408=b_concat(v6406,v6407); (void)v6408;
const BV v6409=f_reject(v6403, v6408); (void)v6409;
return v6409;
}
const BV v6410=x_c; (void)v6410;
const BV v6411=x_arg; (void)v6411;
const BV v6412=f_sibling(v6410, v6411); (void)v6412;
x_arg=v6412;
}
const BV v6413=bt("PyValue"); (void)v6413;
return v6413;
return bi(0);}
BV f_simpleCall(BV x_c, BV x_name, BV x_sig, BV x_args){
(void)x_c;
(void)x_name;
(void)x_sig;
(void)x_args;
const BV v6414=x_sig; (void)v6414;
const BV v6415=bt("PyValue"); (void)v6415;
const BV v6416=bb(b_cmp(v6414,v6415)==0); (void)v6416;
if(v6416.i){
const BV v6417=x_c; (void)v6417;
const BV v6418=x_args; (void)v6418;
const BV v6419=f_pyArgs(v6417, v6418); (void)v6419;
return v6419;
}
const BV v6420=x_name; (void)v6420;
const BV v6421=bt("function"); (void)v6421;
const BV v6422=bb(b_cmp(v6420,v6421)!=0); (void)v6422;
BV x_builtin=v6422; (void)x_builtin;
const BV v6423=x_builtin; (void)v6423;
if(v6423.i){
const BV v6424=x_c; (void)v6424;
const BV v6425=x_name; (void)v6425;
const BV v6426=f_effectOf(v6425); (void)v6426;
const BV v6427=f_requireEffect(v6424, v6426); (void)v6427;
}
const BV v6428=x_sig; (void)v6428;
const BV v6429=f_typeCount(v6428); (void)v6429;
const BV v6430=b_num("1"); (void)v6430;
const BV v6431=bi((int32_t)((uint32_t)v6429.i-(uint32_t)v6430.i)); (void)v6431;
BV x_count=v6431; (void)x_count;
const BV v6432=x_count; (void)v6432;
const BV v6433=x_c; (void)v6433;
const BV v6434=x_args; (void)v6434;
const BV v6435=f_arity(v6433, v6434); (void)v6435;
const BV v6436=bb(b_cmp(v6432,v6435)!=0); (void)v6436;
if(v6436.i){
const BV v6437=x_c; (void)v6437;
const BV v6438=x_name; (void)v6438;
const BV v6439=bt(" expects "); (void)v6439;
const BV v6440=b_concat(v6438,v6439); (void)v6440;
const BV v6441=x_count; (void)v6441;
const BV v6442=b_int_to_text(v6441); (void)v6442;
const BV v6443=b_concat(v6440,v6442); (void)v6443;
const BV v6444=bt(" arguments"); (void)v6444;
const BV v6445=b_concat(v6443,v6444); (void)v6445;
const BV v6446=f_reject(v6437, v6445); (void)v6446;
return v6446;
}
const BV v6447=bt(""); (void)v6447;
BV x_first=v6447; (void)x_first;
const BV v6448=bt(""); (void)v6448;
BV x_second=v6448; (void)x_second;
const BV v6450=b_num("0"); (void)v6450;
const BV v6451=x_count; (void)v6451;
for(int v6449=v6450.i;v6449<v6451.i;v6449++){
BV x_i=bi(v6449); (void)x_i;
const BV v6452=x_sig; (void)v6452;
const BV v6453=x_i; (void)v6453;
const BV v6454=f_typeArg(v6452, v6453); (void)v6454;
BV x_want=v6454; (void)x_want;
const BV v6455=x_c; (void)v6455;
const BV v6456=x_c; (void)v6456;
const BV v6457=x_args; (void)v6457;
const BV v6458=x_i; (void)v6458;
const BV v6459=f_child(v6456, v6457, v6458); (void)v6459;
const BV v6460=x_want; (void)v6460;
const BV v6461=f_inferNode(v6455, v6459, v6460); (void)v6461;
BV x_got=v6461; (void)x_got;
const BV v6462=x_i; (void)v6462;
const BV v6463=b_num("0"); (void)v6463;
const BV v6464=bb(b_cmp(v6462,v6463)==0); (void)v6464;
if(v6464.i){
const BV v6465=x_got; (void)v6465;
x_first=v6465;
}
const BV v6466=x_i; (void)v6466;
const BV v6467=b_num("1"); (void)v6467;
const BV v6468=bb(b_cmp(v6466,v6467)==0); (void)v6468;
if(v6468.i){
const BV v6469=x_got; (void)v6469;
x_second=v6469;
}
const BV v6470=x_builtin; (void)v6470;
const BV v6471=bb(!v6470.i); (void)v6471;
if(v6471.i){
const BV v6472=x_c; (void)v6472;
const BV v6473=x_want; (void)v6473;
const BV v6474=x_got; (void)v6474;
const BV v6475=f_requireType(v6472, v6473, v6474); (void)v6475;
}else{
const BV v6476=x_name; (void)v6476;
const BV v6477=bt("select"); (void)v6477;
const BV v6478=bb(b_cmp(v6476,v6477)!=0); (void)v6478;
BV v6479=v6478;
if(v6478.i){
const BV v6480=x_name; (void)v6480;
const BV v6481=bt("map_get"); (void)v6481;
const BV v6482=bb(b_cmp(v6480,v6481)!=0); (void)v6482;
v6479=v6482;}
const BV v6483=v6479; (void)v6483;
BV v6484=v6483;
if(v6483.i){
const BV v6485=x_name; (void)v6485;
const BV v6486=bt("map_contains"); (void)v6486;
const BV v6487=bb(b_cmp(v6485,v6486)!=0); (void)v6487;
v6484=v6487;}
const BV v6488=v6484; (void)v6488;
BV v6489=v6488;
if(v6488.i){
const BV v6490=x_name; (void)v6490;
const BV v6491=bt("len"); (void)v6491;
const BV v6492=bb(b_cmp(v6490,v6491)==0); (void)v6492;
BV v6493=v6492;
if(v6492.i){
const BV v6494=x_got; (void)v6494;
const BV v6495=f_baseType(v6494); (void)v6495;
const BV v6496=bt("Map"); (void)v6496;
const BV v6497=bb(b_cmp(v6495,v6496)==0); (void)v6497;
v6493=v6497;}
const BV v6498=v6493; (void)v6498;
const BV v6499=bb(!v6498.i); (void)v6499;
v6489=v6499;}
const BV v6500=v6489; (void)v6500;
if(v6500.i){
const BV v6501=x_want; (void)v6501;
const BV v6502=bt("Any"); (void)v6502;
const BV v6503=bb(b_cmp(v6501,v6502)!=0); (void)v6503;
BV v6504=v6503;
if(v6503.i){
const BV v6505=x_want; (void)v6505;
const BV v6506=x_got; (void)v6506;
const BV v6507=bb(b_cmp(v6505,v6506)!=0); (void)v6507;
v6504=v6507;}
const BV v6508=v6504; (void)v6508;
BV v6509=v6508;
if(v6508.i){
const BV v6510=x_want; (void)v6510;
const BV v6511=f_typeCount(v6510); (void)v6511;
const BV v6512=b_num("0"); (void)v6512;
const BV v6513=bb(b_cmp(v6511,v6512)>0); (void)v6513;
BV v6514=v6513;
if(v6513.i){
const BV v6515=x_want; (void)v6515;
const BV v6516=f_baseType(v6515); (void)v6516;
const BV v6517=x_got; (void)v6517;
const BV v6518=f_baseType(v6517); (void)v6518;
const BV v6519=bb(b_cmp(v6516,v6518)==0); (void)v6519;
v6514=v6519;}
const BV v6520=v6514; (void)v6520;
const BV v6521=bb(!v6520.i); (void)v6521;
v6509=v6521;}
const BV v6522=v6509; (void)v6522;
if(v6522.i){
const BV v6523=x_c; (void)v6523;
const BV v6524=bt("argument type "); (void)v6524;
const BV v6525=x_got; (void)v6525;
const BV v6526=b_concat(v6524,v6525); (void)v6526;
const BV v6527=bt(" does not match "); (void)v6527;
const BV v6528=b_concat(v6526,v6527); (void)v6528;
const BV v6529=x_want; (void)v6529;
const BV v6530=b_concat(v6528,v6529); (void)v6530;
const BV v6531=f_reject(v6523, v6530); (void)v6531;
return v6531;
}
}
}
}
const BV v6532=x_first; (void)v6532;
const BV v6533=b_num("0"); (void)v6533;
const BV v6534=f_typeArg(v6532, v6533); (void)v6534;
BV x_inner=v6534; (void)x_inner;
const BV v6535=x_first; (void)v6535;
const BV v6536=f_baseType(v6535); (void)v6536;
BV x_outer=v6536; (void)x_outer;
const BV v6537=x_name; (void)v6537;
const BV v6538=bt("print"); (void)v6538;
const BV v6539=bb(b_cmp(v6537,v6538)==0); (void)v6539;
BV v6540=v6539;
if(v6539.i){
const BV v6541=x_first; (void)v6541;
const BV v6542=bt("Bytes"); (void)v6542;
const BV v6543=bb(b_cmp(v6541,v6542)==0); (void)v6543;
v6540=v6543;}
const BV v6544=v6540; (void)v6544;
if(v6544.i){
const BV v6545=x_c; (void)v6545;
const BV v6546=bt("print expects text_from_utf8 conversion for Bytes"); (void)v6546;
const BV v6547=f_reject(v6545, v6546); (void)v6547;
return v6547;
}
const BV v6548=x_name; (void)v6548;
const BV v6549=bt("select"); (void)v6549;
const BV v6550=bb(b_cmp(v6548,v6549)==0); (void)v6550;
if(v6550.i){
const BV v6551=x_first; (void)v6551;
BV x_channelTy=v6551; (void)x_channelTy;
const BV v6552=x_outer; (void)v6552;
const BV v6553=bt("Array"); (void)v6553;
const BV v6554=bb(b_cmp(v6552,v6553)==0); (void)v6554;
if(v6554.i){
const BV v6555=x_inner; (void)v6555;
x_channelTy=v6555;
}
const BV v6556=x_channelTy; (void)v6556;
const BV v6557=f_baseType(v6556); (void)v6557;
const BV v6558=bt("Channel"); (void)v6558;
const BV v6559=bb(b_cmp(v6557,v6558)!=0); (void)v6559;
BV v6560=v6559;
if(!v6559.i){
const BV v6561=x_channelTy; (void)v6561;
const BV v6562=f_typeCount(v6561); (void)v6562;
const BV v6563=b_num("1"); (void)v6563;
const BV v6564=bb(b_cmp(v6562,v6563)!=0); (void)v6564;
v6560=v6564;}
const BV v6565=v6560; (void)v6565;
if(v6565.i){
const BV v6566=x_c; (void)v6566;
const BV v6567=bt("select expects Channel<T> or Array<Channel<T>>"); (void)v6567;
const BV v6568=f_reject(v6566, v6567); (void)v6568;
return v6568;
}
const BV v6569=bt("Option"); (void)v6569;
const BV v6570=x_channelTy; (void)v6570;
const BV v6571=b_num("0"); (void)v6571;
const BV v6572=f_typeArg(v6570, v6571); (void)v6572;
const BV v6573=f_applied(v6569, v6572); (void)v6573;
return v6573;
}
const BV v6574=x_name; (void)v6574;
const BV v6575=bt("map_get"); (void)v6575;
const BV v6576=bb(b_cmp(v6574,v6575)==0); (void)v6576;
BV v6577=v6576;
if(!v6576.i){
const BV v6578=x_name; (void)v6578;
const BV v6579=bt("map_contains"); (void)v6579;
const BV v6580=bb(b_cmp(v6578,v6579)==0); (void)v6580;
v6577=v6580;}
const BV v6581=v6577; (void)v6581;
if(v6581.i){
const BV v6582=x_outer; (void)v6582;
const BV v6583=bt("Map"); (void)v6583;
const BV v6584=bb(b_cmp(v6582,v6583)!=0); (void)v6584;
BV v6585=v6584;
if(!v6584.i){
const BV v6586=x_first; (void)v6586;
const BV v6587=f_typeCount(v6586); (void)v6587;
const BV v6588=b_num("2"); (void)v6588;
const BV v6589=bb(b_cmp(v6587,v6588)!=0); (void)v6589;
v6585=v6589;}
const BV v6590=v6585; (void)v6590;
if(v6590.i){
const BV v6591=x_c; (void)v6591;
const BV v6592=x_name; (void)v6592;
const BV v6593=bt(" expects Map<K,V> as its first argument"); (void)v6593;
const BV v6594=b_concat(v6592,v6593); (void)v6594;
const BV v6595=f_reject(v6591, v6594); (void)v6595;
return v6595;
}
const BV v6596=x_c; (void)v6596;
const BV v6597=x_inner; (void)v6597;
const BV v6598=x_second; (void)v6598;
const BV v6599=f_requireType(v6596, v6597, v6598); (void)v6599;
const BV v6600=x_name; (void)v6600;
const BV v6601=bt("map_get"); (void)v6601;
const BV v6602=bb(b_cmp(v6600,v6601)==0); (void)v6602;
if(v6602.i){
const BV v6603=bt("Option"); (void)v6603;
const BV v6604=x_first; (void)v6604;
const BV v6605=b_num("1"); (void)v6605;
const BV v6606=f_typeArg(v6604, v6605); (void)v6606;
const BV v6607=f_applied(v6603, v6606); (void)v6607;
return v6607;
}
}
const BV v6608=x_name; (void)v6608;
const BV v6609=bt("some"); (void)v6609;
const BV v6610=bb(b_cmp(v6608,v6609)==0); (void)v6610;
if(v6610.i){
const BV v6611=bt("Option"); (void)v6611;
const BV v6612=x_first; (void)v6612;
const BV v6613=f_applied(v6611, v6612); (void)v6613;
return v6613;
}
const BV v6614=x_name; (void)v6614;
const BV v6615=bt("ok"); (void)v6615;
const BV v6616=bb(b_cmp(v6614,v6615)==0); (void)v6616;
if(v6616.i){
const BV v6617=bt("Result"); (void)v6617;
const BV v6618=x_first; (void)v6618;
const BV v6619=bt(", Any"); (void)v6619;
const BV v6620=b_concat(v6618,v6619); (void)v6620;
const BV v6621=f_applied(v6617, v6620); (void)v6621;
return v6621;
}
const BV v6622=x_name; (void)v6622;
const BV v6623=bt("err"); (void)v6623;
const BV v6624=bb(b_cmp(v6622,v6623)==0); (void)v6624;
if(v6624.i){
const BV v6625=bt("Result"); (void)v6625;
const BV v6626=bt("Any, "); (void)v6626;
const BV v6627=x_first; (void)v6627;
const BV v6628=b_concat(v6626,v6627); (void)v6628;
const BV v6629=f_applied(v6625, v6628); (void)v6629;
return v6629;
}
const BV v6630=x_name; (void)v6630;
const BV v6631=bt("atomic"); (void)v6631;
const BV v6632=bb(b_cmp(v6630,v6631)==0); (void)v6632;
if(v6632.i){
const BV v6633=bt("Atomic"); (void)v6633;
const BV v6634=x_first; (void)v6634;
const BV v6635=f_applied(v6633, v6634); (void)v6635;
return v6635;
}
const BV v6636=x_name; (void)v6636;
const BV v6637=bt("mutex"); (void)v6637;
const BV v6638=bb(b_cmp(v6636,v6637)==0); (void)v6638;
if(v6638.i){
const BV v6639=bt("Mutex"); (void)v6639;
const BV v6640=x_first; (void)v6640;
const BV v6641=f_applied(v6639, v6640); (void)v6641;
return v6641;
}
const BV v6642=x_inner; (void)v6642;
const BV v6643=bt(""); (void)v6643;
const BV v6644=bb(b_cmp(v6642,v6643)!=0); (void)v6644;
if(v6644.i){
const BV v6645=x_name; (void)v6645;
const BV v6646=bt("recv_cancel"); (void)v6646;
const BV v6647=bb(b_cmp(v6645,v6646)==0); (void)v6647;
if(v6647.i){
const BV v6648=bt("Option"); (void)v6648;
const BV v6649=x_inner; (void)v6649;
const BV v6650=f_applied(v6648, v6649); (void)v6650;
return v6650;
}
const BV v6651=x_name; (void)v6651;
const BV v6652=bt("recv"); (void)v6652;
const BV v6653=bb(b_cmp(v6651,v6652)==0); (void)v6653;
BV v6654=v6653;
if(!v6653.i){
const BV v6655=x_name; (void)v6655;
const BV v6656=bt("atomic_load"); (void)v6656;
const BV v6657=bb(b_cmp(v6655,v6656)==0); (void)v6657;
v6654=v6657;}
const BV v6658=v6654; (void)v6658;
BV v6659=v6658;
if(!v6658.i){
const BV v6660=x_name; (void)v6660;
const BV v6661=bt("mutex_get"); (void)v6661;
const BV v6662=bb(b_cmp(v6660,v6661)==0); (void)v6662;
v6659=v6662;}
const BV v6663=v6659; (void)v6663;
if(v6663.i){
const BV v6664=x_inner; (void)v6664;
return v6664;
}
const BV v6665=x_name; (void)v6665;
const BV v6666=bt("unwrap"); (void)v6666;
const BV v6667=bb(b_cmp(v6665,v6666)==0); (void)v6667;
BV v6668=v6667;
if(v6667.i){
const BV v6669=x_outer; (void)v6669;
const BV v6670=bt("Result"); (void)v6670;
const BV v6671=bb(b_cmp(v6669,v6670)==0); (void)v6671;
BV v6672=v6671;
if(!v6671.i){
const BV v6673=x_outer; (void)v6673;
const BV v6674=bt("Option"); (void)v6674;
const BV v6675=bb(b_cmp(v6673,v6674)==0); (void)v6675;
v6672=v6675;}
const BV v6676=v6672; (void)v6676;
v6668=v6676;}
const BV v6677=v6668; (void)v6677;
if(v6677.i){
const BV v6678=x_inner; (void)v6678;
return v6678;
}
const BV v6679=x_name; (void)v6679;
const BV v6680=bt("send"); (void)v6680;
const BV v6681=bb(b_cmp(v6679,v6680)==0); (void)v6681;
BV v6682=v6681;
if(!v6681.i){
const BV v6683=x_name; (void)v6683;
const BV v6684=bt("atomic_store"); (void)v6684;
const BV v6685=bb(b_cmp(v6683,v6684)==0); (void)v6685;
v6682=v6685;}
const BV v6686=v6682; (void)v6686;
BV v6687=v6686;
if(!v6686.i){
const BV v6688=x_name; (void)v6688;
const BV v6689=bt("mutex_set"); (void)v6689;
const BV v6690=bb(b_cmp(v6688,v6689)==0); (void)v6690;
v6687=v6690;}
const BV v6691=v6687; (void)v6691;
if(v6691.i){
const BV v6692=x_c; (void)v6692;
const BV v6693=x_inner; (void)v6693;
const BV v6694=x_second; (void)v6694;
const BV v6695=f_requireType(v6692, v6693, v6694); (void)v6695;
}
}
const BV v6696=x_c; (void)v6696;
const BV v6697=x_args; (void)v6697;
const BV v6698=b_num("1"); (void)v6698;
const BV v6699=f_child(v6696, v6697, v6698); (void)v6699;
BV x_sent=v6699; (void)x_sent;
const BV v6700=x_name; (void)v6700;
const BV v6701=bt("send"); (void)v6701;
const BV v6702=bb(b_cmp(v6700,v6701)==0); (void)v6702;
BV v6703=v6702;
if(v6702.i){
const BV v6704=x_c; (void)v6704;
const BV v6705=x_sent; (void)v6705;
const BV v6706=f_tag(v6704, v6705); (void)v6706;
const BV v6707=bt("NameExpr"); (void)v6707;
const BV v6708=bb(b_cmp(v6706,v6707)==0); (void)v6708;
v6703=v6708;}
const BV v6709=v6703; (void)v6709;
if(v6709.i){
const BV v6710=x_c; (void)v6710;
const BV v6711=x_c; (void)v6711;
const BV v6712=x_sent; (void)v6712;
const BV v6713=b_num("1"); (void)v6713;
const BV v6714=f_atom(v6711, v6712, v6713); (void)v6714;
const BV v6715=f_lookup(v6710, v6714); (void)v6715;
BV x_key=v6715; (void)x_key;
const BV v6716=x_c; (void)v6716;
const BV v6717=x_key; (void)v6717;
const BV v6718=f_moveKey(v6716, v6717); (void)v6718;
}
const BV v6719=x_sig; (void)v6719;
const BV v6720=x_count; (void)v6720;
const BV v6721=f_typeArg(v6719, v6720); (void)v6721;
return v6721;
return bi(0);}
BV f_declaredCall(BV x_c, BV x_decl, BV x_args, BV x_receiver){
(void)x_c;
(void)x_decl;
(void)x_args;
(void)x_receiver;
const BV v6722=x_c; (void)v6722;
const BV v6723=x_decl; (void)v6723;
const BV v6724=b_num("1"); (void)v6724;
const BV v6725=f_atom(v6722, v6723, v6724); (void)v6725;
BV x_name=v6725; (void)x_name;
const BV v6726=x_c; (void)v6726;
const BV v6727=x_decl; (void)v6727;
const BV v6728=b_num("2"); (void)v6728;
const BV v6729=f_child(v6726, v6727, v6728); (void)v6729;
BV x_params=v6729; (void)x_params;
const BV v6730=x_c; (void)v6730;
const BV v6731=x_decl; (void)v6731;
const BV v6732=b_num("5"); (void)v6732;
const BV v6733=f_child(v6730, v6731, v6732); (void)v6733;
BV x_generics=v6733; (void)x_generics;
const BV v6734=x_c; (void)v6734;
const BV v6735=x_decl; (void)v6735;
const BV v6736=b_num("6"); (void)v6736;
const BV v6737=f_child(v6734, v6735, v6736); (void)v6737;
BV x_fx=v6737; (void)x_fx;
const BV v6738=x_c; (void)v6738;
const BV v6739=x_decl; (void)v6739;
const BV v6740=f_tag(v6738, v6739); (void)v6740;
const BV v6741=bt("ExternDecl"); (void)v6741;
const BV v6742=bb(b_cmp(v6740,v6741)==0); (void)v6742;
if(v6742.i){
const BV v6743=x_c; (void)v6743;
const BV v6744=x_decl; (void)v6744;
const BV v6745=b_num("5"); (void)v6745;
const BV v6746=f_child(v6743, v6744, v6745); (void)v6746;
x_fx=v6746;
const BV v6747=x_c; (void)v6747;
const BV v6748=x_decl; (void)v6748;
const BV v6749=b_num("6"); (void)v6749;
const BV v6750=f_child(v6747, v6748, v6749); (void)v6750;
x_generics=v6750;
}
const BV v6751=x_c; (void)v6751;
const BV v6752=x_decl; (void)v6752;
const BV v6753=b_num("8"); (void)v6753;
const BV v6754=f_atom(v6751, v6752, v6753); (void)v6754;
const BV v6755=bt("true"); (void)v6755;
const BV v6756=bb(b_cmp(v6754,v6755)==0); (void)v6756;
BV x_delayed=v6756; (void)x_delayed;
const BV v6757=b_num("0"); (void)v6757;
BV x_skip=v6757; (void)x_skip;
const BV v6758=x_receiver; (void)v6758;
const BV v6759=bt(""); (void)v6759;
const BV v6760=bb(b_cmp(v6758,v6759)!=0); (void)v6760;
if(v6760.i){
const BV v6761=b_num("1"); (void)v6761;
x_skip=v6761;
}
const BV v6762=x_delayed; (void)v6762;
if(v6762.i){
const BV v6763=x_c; (void)v6763;
const BV v6764=bt("concurrency"); (void)v6764;
const BV v6765=f_requireEffect(v6763, v6764); (void)v6765;
}
const BV v6767=b_num("0"); (void)v6767;
const BV v6768=x_c; (void)v6768;
const BV v6769=x_fx; (void)v6769;
const BV v6770=f_arity(v6768, v6769); (void)v6770;
for(int v6766=v6767.i;v6766<v6770.i;v6766++){
BV x_i=bi(v6766); (void)x_i;
const BV v6771=x_c; (void)v6771;
const BV v6772=x_c; (void)v6772;
const BV v6773=x_fx; (void)v6773;
const BV v6774=x_i; (void)v6774;
const BV v6775=f_atom(v6772, v6773, v6774); (void)v6775;
const BV v6776=f_requireEffect(v6771, v6775); (void)v6776;
}
const BV v6777=x_c; (void)v6777;
const BV v6778=x_decl; (void)v6778;
const BV v6779=f_tag(v6777, v6778); (void)v6779;
const BV v6780=bt("ExternDecl"); (void)v6780;
const BV v6781=bb(b_cmp(v6779,v6780)!=0); (void)v6781;
if(v6781.i){
const BV v6782=x_c; (void)v6782;
const BV v6783=x_decl; (void)v6783;
const BV v6784=f_recordCall(v6782, v6783); (void)v6784;
}
const BV v6785=x_c; (void)v6785;
const BV v6786=x_params; (void)v6786;
const BV v6787=f_arity(v6785, v6786); (void)v6787;
const BV v6788=x_skip; (void)v6788;
const BV v6789=bi((int32_t)((uint32_t)v6787.i-(uint32_t)v6788.i)); (void)v6789;
BV x_count=v6789; (void)x_count;
const BV v6790=x_count; (void)v6790;
const BV v6791=x_c; (void)v6791;
const BV v6792=x_args; (void)v6792;
const BV v6793=f_arity(v6791, v6792); (void)v6793;
const BV v6794=bb(b_cmp(v6790,v6793)!=0); (void)v6794;
if(v6794.i){
const BV v6795=x_c; (void)v6795;
const BV v6796=x_name; (void)v6796;
const BV v6797=bt(" expects "); (void)v6797;
const BV v6798=b_concat(v6796,v6797); (void)v6798;
const BV v6799=x_count; (void)v6799;
const BV v6800=b_int_to_text(v6799); (void)v6800;
const BV v6801=b_concat(v6798,v6800); (void)v6801;
const BV v6802=bt(" arguments"); (void)v6802;
const BV v6803=b_concat(v6801,v6802); (void)v6803;
const BV v6804=f_reject(v6795, v6803); (void)v6804;
return v6804;
}
const BV v6805=x_skip; (void)v6805;
const BV v6806=b_num("1"); (void)v6806;
const BV v6807=bb(b_cmp(v6805,v6806)==0); (void)v6807;
if(v6807.i){
const BV v6808=x_c; (void)v6808;
const BV v6809=x_c; (void)v6809;
const BV v6810=x_c; (void)v6810;
const BV v6811=x_params; (void)v6811;
const BV v6812=b_num("0"); (void)v6812;
const BV v6813=f_child(v6810, v6811, v6812); (void)v6813;
const BV v6814=b_num("2"); (void)v6814;
const BV v6815=f_typeAt(v6809, v6813, v6814); (void)v6815;
const BV v6816=x_receiver; (void)v6816;
const BV v6817=f_requireType(v6808, v6815, v6816); (void)v6817;
}
const BV v6818=b_map(); (void)v6818;
const BV v6819=bt("#"); (void)v6819;
const BV v6820=bt(""); (void)v6820;
b_put(v6818,v6819,v6820);
BV x_mapping=v6818; (void)x_mapping;
const BV v6822=b_num("0"); (void)v6822;
const BV v6823=b_num("2"); (void)v6823;
for(int v6821=v6822.i;v6821<v6823.i;v6821++){
BV x_passIndex=bi(v6821); (void)x_passIndex;
const BV v6825=b_num("0"); (void)v6825;
const BV v6826=x_count; (void)v6826;
for(int v6824=v6825.i;v6824<v6826.i;v6824++){
BV x_i=bi(v6824); (void)x_i;
const BV v6827=x_c; (void)v6827;
const BV v6828=x_args; (void)v6828;
const BV v6829=x_i; (void)v6829;
const BV v6830=f_child(v6827, v6828, v6829); (void)v6830;
BV x_arg=v6830; (void)x_arg;
const BV v6831=x_c; (void)v6831;
const BV v6832=x_arg; (void)v6832;
const BV v6833=f_tag(v6831, v6832); (void)v6833;
const BV v6834=bt("LambdaExpr"); (void)v6834;
const BV v6835=bb(b_cmp(v6833,v6834)==0); (void)v6835;
const BV v6836=x_passIndex; (void)v6836;
const BV v6837=b_num("1"); (void)v6837;
const BV v6838=bb(b_cmp(v6836,v6837)==0); (void)v6838;
const BV v6839=bb(b_cmp(v6835,v6838)==0); (void)v6839;
if(v6839.i){
const BV v6840=x_c; (void)v6840;
const BV v6841=x_c; (void)v6841;
const BV v6842=x_params; (void)v6842;
const BV v6843=x_i; (void)v6843;
const BV v6844=x_skip; (void)v6844;
const BV v6845=bi((int32_t)((uint32_t)v6843.i+(uint32_t)v6844.i)); (void)v6845;
const BV v6846=f_child(v6841, v6842, v6845); (void)v6846;
const BV v6847=b_num("2"); (void)v6847;
const BV v6848=f_typeAt(v6840, v6846, v6847); (void)v6848;
BV x_formal=v6848; (void)x_formal;
const BV v6849=x_c; (void)v6849;
const BV v6850=x_arg; (void)v6850;
const BV v6851=x_formal; (void)v6851;
const BV v6852=x_mapping; (void)v6852;
const BV v6853=f_subst(v6851, v6852); (void)v6853;
const BV v6854=f_inferNode(v6849, v6850, v6853); (void)v6854;
BV x_actual=v6854; (void)x_actual;
const BV v6855=x_c; (void)v6855;
const BV v6856=x_formal; (void)v6856;
const BV v6857=x_actual; (void)v6857;
const BV v6858=x_generics; (void)v6858;
const BV v6859=x_mapping; (void)v6859;
const BV v6860=f_unify(v6855, v6856, v6857, v6858, v6859); (void)v6860;
}
}
}
const BV v6862=b_num("0"); (void)v6862;
const BV v6863=x_c; (void)v6863;
const BV v6864=x_generics; (void)v6864;
const BV v6865=f_arity(v6863, v6864); (void)v6865;
for(int v6861=v6862.i;v6861<v6865.i;v6861++){
BV x_i=bi(v6861); (void)x_i;
const BV v6866=x_c; (void)v6866;
const BV v6867=x_generics; (void)v6867;
const BV v6868=x_i; (void)v6868;
const BV v6869=f_atom(v6866, v6867, v6868); (void)v6869;
BV x_param=v6869; (void)x_param;
const BV v6870=x_mapping; (void)v6870;
const BV v6871=x_param; (void)v6871;
const BV v6872=b_map_contains(v6870, v6871); (void)v6872;
if(v6872.i){
const BV v6873=x_c; (void)v6873;
const BV v6874=bt("actual:"); (void)v6874;
const BV v6875=x_args; (void)v6875;
const BV v6876=b_int_to_text(v6875); (void)v6876;
const BV v6877=b_concat(v6874,v6876); (void)v6877;
const BV v6878=bt(":"); (void)v6878;
const BV v6879=b_concat(v6877,v6878); (void)v6879;
const BV v6880=x_param; (void)v6880;
const BV v6881=b_concat(v6879,v6880); (void)v6881;
const BV v6882=x_mapping; (void)v6882;
const BV v6883=x_param; (void)v6883;
const BV v6884=b_at(v6882,v6883); (void)v6884;
const BV v6885=f_save(v6873, v6881, v6884); (void)v6885;
}
}
const BV v6886=x_c; (void)v6886;
const BV v6887=x_decl; (void)v6887;
const BV v6888=b_num("7"); (void)v6888;
const BV v6889=f_child(v6886, v6887, v6888); (void)v6889;
BV x_bounds=v6889; (void)x_bounds;
const BV v6891=b_num("0"); (void)v6891;
const BV v6892=x_c; (void)v6892;
const BV v6893=x_bounds; (void)v6893;
const BV v6894=f_arity(v6892, v6893); (void)v6894;
for(int v6890=v6891.i;v6890<v6894.i;v6890++){
BV x_i=bi(v6890); (void)x_i;
const BV v6895=x_c; (void)v6895;
const BV v6896=x_bounds; (void)v6896;
const BV v6897=x_i; (void)v6897;
const BV v6898=f_child(v6895, v6896, v6897); (void)v6898;
BV x_pair=v6898; (void)x_pair;
const BV v6899=x_c; (void)v6899;
const BV v6900=x_pair; (void)v6900;
const BV v6901=b_num("0"); (void)v6901;
const BV v6902=f_atom(v6899, v6900, v6901); (void)v6902;
BV x_key=v6902; (void)x_key;
const BV v6903=x_c; (void)v6903;
const BV v6904=x_pair; (void)v6904;
const BV v6905=b_num("1"); (void)v6905;
const BV v6906=f_atom(v6903, v6904, v6905); (void)v6906;
BV x_iface=v6906; (void)x_iface;
const BV v6907=x_mapping; (void)v6907;
const BV v6908=x_key; (void)v6908;
const BV v6909=b_map_contains(v6907, v6908); (void)v6909;
const BV v6910=bb(!v6909.i); (void)v6910;
if(v6910.i){
const BV v6911=x_c; (void)v6911;
const BV v6912=bt("cannot infer constrained generic parameter "); (void)v6912;
const BV v6913=x_key; (void)v6913;
const BV v6914=b_concat(v6912,v6913); (void)v6914;
const BV v6915=f_reject(v6911, v6914); (void)v6915;
return v6915;
}
const BV v6916=x_mapping; (void)v6916;
const BV v6917=x_key; (void)v6917;
const BV v6918=b_at(v6916,v6917); (void)v6918;
BV x_actual=v6918; (void)x_actual;
const BV v6919=x_c; (void)v6919;
const BV v6920=bt("impl:"); (void)v6920;
const BV v6921=x_actual; (void)v6921;
const BV v6922=f_baseType(v6921); (void)v6922;
const BV v6923=b_concat(v6920,v6922); (void)v6923;
const BV v6924=bt(":"); (void)v6924;
const BV v6925=b_concat(v6923,v6924); (void)v6925;
const BV v6926=x_iface; (void)v6926;
const BV v6927=b_concat(v6925,v6926); (void)v6927;
const BV v6928=f_number(v6919, v6927); (void)v6928;
const BV v6929=b_num("0"); (void)v6929;
const BV v6930=bb(b_cmp(v6928,v6929)==0); (void)v6930;
if(v6930.i){
const BV v6931=x_c; (void)v6931;
const BV v6932=bt("type "); (void)v6932;
const BV v6933=x_actual; (void)v6933;
const BV v6934=b_concat(v6932,v6933); (void)v6934;
const BV v6935=bt(" does not implement "); (void)v6935;
const BV v6936=b_concat(v6934,v6935); (void)v6936;
const BV v6937=x_iface; (void)v6937;
const BV v6938=b_concat(v6936,v6937); (void)v6938;
const BV v6939=f_reject(v6931, v6938); (void)v6939;
return v6939;
}
}
const BV v6940=x_c; (void)v6940;
const BV v6941=x_decl; (void)v6941;
const BV v6942=b_num("3"); (void)v6942;
const BV v6943=f_typeAt(v6940, v6941, v6942); (void)v6943;
const BV v6944=x_mapping; (void)v6944;
const BV v6945=f_subst(v6943, v6944); (void)v6945;
BV x_result=v6945; (void)x_result;
const BV v6946=x_delayed; (void)v6946;
if(v6946.i){
const BV v6947=bt("Future"); (void)v6947;
const BV v6948=x_result; (void)v6948;
const BV v6949=f_applied(v6947, v6948); (void)v6949;
return v6949;
}
const BV v6950=x_result; (void)v6950;
return v6950;
return bi(0);}
BV f_callType(BV x_c, BV x_callee, BV x_args){
(void)x_c;
(void)x_callee;
(void)x_args;
const BV v6951=x_c; (void)v6951;
const BV v6952=x_callee; (void)v6952;
const BV v6953=b_num("1"); (void)v6953;
const BV v6954=f_atom(v6951, v6952, v6953); (void)v6954;
BV x_name=v6954; (void)x_name;
const BV v6955=x_c; (void)v6955;
const BV v6956=x_callee; (void)v6956;
const BV v6957=f_tag(v6955, v6956); (void)v6957;
const BV v6958=bt("FieldExpr"); (void)v6958;
const BV v6959=bb(b_cmp(v6957,v6958)==0); (void)v6959;
if(v6959.i){
const BV v6960=x_c; (void)v6960;
const BV v6961=x_callee; (void)v6961;
const BV v6962=b_num("1"); (void)v6962;
const BV v6963=f_child(v6960, v6961, v6962); (void)v6963;
BV x_obj=v6963; (void)x_obj;
const BV v6964=x_c; (void)v6964;
const BV v6965=x_obj; (void)v6965;
const BV v6966=b_num("1"); (void)v6966;
const BV v6967=f_atom(v6964, v6965, v6966); (void)v6967;
BV x_owner=v6967; (void)x_owner;
const BV v6968=x_c; (void)v6968;
const BV v6969=x_callee; (void)v6969;
const BV v6970=b_num("2"); (void)v6970;
const BV v6971=f_atom(v6968, v6969, v6970); (void)v6971;
BV x_field=v6971; (void)x_field;
const BV v6972=x_c; (void)v6972;
const BV v6973=x_obj; (void)v6973;
const BV v6974=f_tag(v6972, v6973); (void)v6974;
const BV v6975=bt("NameExpr"); (void)v6975;
const BV v6976=bb(b_cmp(v6974,v6975)==0); (void)v6976;
BV v6977=v6976;
if(v6976.i){
const BV v6978=x_c; (void)v6978;
const BV v6979=bt("enum:"); (void)v6979;
const BV v6980=x_owner; (void)v6980;
const BV v6981=b_concat(v6979,v6980); (void)v6981;
const BV v6982=f_number(v6978, v6981); (void)v6982;
const BV v6983=b_num("0"); (void)v6983;
const BV v6984=bb(b_cmp(v6982,v6983)!=0); (void)v6984;
v6977=v6984;}
const BV v6985=v6977; (void)v6985;
if(v6985.i){
const BV v6986=x_c; (void)v6986;
const BV v6987=x_owner; (void)v6987;
const BV v6988=x_field; (void)v6988;
const BV v6989=x_args; (void)v6989;
const BV v6990=f_variantType(v6986, v6987, v6988, v6989); (void)v6990;
return v6990;
}
const BV v6991=x_c; (void)v6991;
const BV v6992=x_obj; (void)v6992;
const BV v6993=bt(""); (void)v6993;
const BV v6994=f_inferNode(v6991, v6992, v6993); (void)v6994;
BV x_receiver=v6994; (void)x_receiver;
const BV v6995=x_receiver; (void)v6995;
const BV v6996=bt("PyValue"); (void)v6996;
const BV v6997=bb(b_cmp(v6995,v6996)==0); (void)v6997;
if(v6997.i){
const BV v6998=x_c; (void)v6998;
const BV v6999=x_args; (void)v6999;
const BV v7000=f_pyArgs(v6998, v6999); (void)v7000;
return v7000;
}
const BV v7001=x_c; (void)v7001;
const BV v7002=bt("method:"); (void)v7002;
const BV v7003=x_receiver; (void)v7003;
const BV v7004=f_baseType(v7003); (void)v7004;
const BV v7005=b_concat(v7002,v7004); (void)v7005;
const BV v7006=bt("."); (void)v7006;
const BV v7007=b_concat(v7005,v7006); (void)v7007;
const BV v7008=x_field; (void)v7008;
const BV v7009=b_concat(v7007,v7008); (void)v7009;
const BV v7010=f_number(v7001, v7009); (void)v7010;
BV x_method=v7010; (void)x_method;
const BV v7011=x_method; (void)v7011;
const BV v7012=b_num("0"); (void)v7012;
const BV v7013=bb(b_cmp(v7011,v7012)==0); (void)v7013;
if(v7013.i){
const BV v7014=x_c; (void)v7014;
const BV v7015=bt("no method "); (void)v7015;
const BV v7016=x_field; (void)v7016;
const BV v7017=b_concat(v7015,v7016); (void)v7017;
const BV v7018=bt(" for "); (void)v7018;
const BV v7019=b_concat(v7017,v7018); (void)v7019;
const BV v7020=x_receiver; (void)v7020;
const BV v7021=b_concat(v7019,v7020); (void)v7021;
const BV v7022=f_reject(v7014, v7021); (void)v7022;
return v7022;
}
const BV v7023=x_c; (void)v7023;
const BV v7024=x_method; (void)v7024;
const BV v7025=x_args; (void)v7025;
const BV v7026=x_receiver; (void)v7026;
const BV v7027=f_declaredCall(v7023, v7024, v7025, v7026); (void)v7027;
return v7027;
}
const BV v7028=x_c; (void)v7028;
const BV v7029=x_callee; (void)v7029;
const BV v7030=f_tag(v7028, v7029); (void)v7030;
const BV v7031=bt("NameExpr"); (void)v7031;
const BV v7032=bb(b_cmp(v7030,v7031)==0); (void)v7032;
if(v7032.i){
const BV v7033=x_name; (void)v7033;
const BV v7034=bt("py_from"); (void)v7034;
const BV v7035=bb(b_cmp(v7033,v7034)==0); (void)v7035;
if(v7035.i){
const BV v7036=x_c; (void)v7036;
const BV v7037=x_args; (void)v7037;
const BV v7038=f_arity(v7036, v7037); (void)v7038;
const BV v7039=b_num("1"); (void)v7039;
const BV v7040=bb(b_cmp(v7038,v7039)!=0); (void)v7040;
if(v7040.i){
const BV v7041=x_c; (void)v7041;
const BV v7042=bt("py_from expects one argument"); (void)v7042;
const BV v7043=f_reject(v7041, v7042); (void)v7043;
return v7043;
}
const BV v7044=x_c; (void)v7044;
const BV v7045=x_args; (void)v7045;
const BV v7046=f_pyArgs(v7044, v7045); (void)v7046;
return v7046;
}
const BV v7047=bt(" py_int py_bool py_float py_text py_len "); (void)v7047;
const BV v7048=bt(" "); (void)v7048;
const BV v7049=x_name; (void)v7049;
const BV v7050=b_concat(v7048,v7049); (void)v7050;
const BV v7051=bt(" "); (void)v7051;
const BV v7052=b_concat(v7050,v7051); (void)v7052;
const BV v7053=b_text_contains(v7047, v7052); (void)v7053;
if(v7053.i){
const BV v7054=x_c; (void)v7054;
const BV v7055=bt("ffi"); (void)v7055;
const BV v7056=f_requireEffect(v7054, v7055); (void)v7056;
const BV v7057=x_c; (void)v7057;
const BV v7058=x_args; (void)v7058;
const BV v7059=f_arity(v7057, v7058); (void)v7059;
const BV v7060=b_num("1"); (void)v7060;
const BV v7061=bb(b_cmp(v7059,v7060)!=0); (void)v7061;
BV v7062=v7061;
if(!v7061.i){
const BV v7063=x_c; (void)v7063;
const BV v7064=x_c; (void)v7064;
const BV v7065=x_args; (void)v7065;
const BV v7066=b_num("0"); (void)v7066;
const BV v7067=f_child(v7064, v7065, v7066); (void)v7067;
const BV v7068=bt(""); (void)v7068;
const BV v7069=f_inferNode(v7063, v7067, v7068); (void)v7069;
const BV v7070=bt("PyValue"); (void)v7070;
const BV v7071=bb(b_cmp(v7069,v7070)!=0); (void)v7071;
v7062=v7071;}
const BV v7072=v7062; (void)v7072;
if(v7072.i){
const BV v7073=x_c; (void)v7073;
const BV v7074=x_name; (void)v7074;
const BV v7075=bt(" expects PyValue"); (void)v7075;
const BV v7076=b_concat(v7074,v7075); (void)v7076;
const BV v7077=f_reject(v7073, v7076); (void)v7077;
return v7077;
}
const BV v7078=x_name; (void)v7078;
const BV v7079=bt("py_float"); (void)v7079;
const BV v7080=bb(b_cmp(v7078,v7079)==0); (void)v7080;
if(v7080.i){
const BV v7081=bt("Float64"); (void)v7081;
return v7081;
}
const BV v7082=x_name; (void)v7082;
const BV v7083=bt("py_text"); (void)v7083;
const BV v7084=bb(b_cmp(v7082,v7083)==0); (void)v7084;
if(v7084.i){
const BV v7085=bt("Text"); (void)v7085;
return v7085;
}
const BV v7086=x_name; (void)v7086;
const BV v7087=bt("py_bool"); (void)v7087;
const BV v7088=bb(b_cmp(v7086,v7087)==0); (void)v7088;
if(v7088.i){
const BV v7089=bt("Bool"); (void)v7089;
return v7089;
}
const BV v7090=bt("Int32"); (void)v7090;
return v7090;
}
const BV v7091=x_c; (void)v7091;
const BV v7092=bt("pipeline:"); (void)v7092;
const BV v7093=x_name; (void)v7093;
const BV v7094=b_concat(v7092,v7093); (void)v7094;
const BV v7095=f_number(v7091, v7094); (void)v7095;
BV x_pipelineId=v7095; (void)x_pipelineId;
const BV v7096=x_pipelineId; (void)v7096;
const BV v7097=b_num("0"); (void)v7097;
const BV v7098=bb(b_cmp(v7096,v7097)!=0); (void)v7098;
if(v7098.i){
const BV v7099=x_c; (void)v7099;
const BV v7100=x_pipelineId; (void)v7100;
const BV v7101=x_args; (void)v7101;
const BV v7102=f_pipelineCall(v7099, v7100, v7101); (void)v7102;
return v7102;
}
const BV v7103=x_name; (void)v7103;
const BV v7104=f_intrinsic(v7103); (void)v7104;
BV x_sig=v7104; (void)x_sig;
const BV v7105=x_sig; (void)v7105;
const BV v7106=bt(""); (void)v7106;
const BV v7107=bb(b_cmp(v7105,v7106)!=0); (void)v7107;
if(v7107.i){
const BV v7108=x_c; (void)v7108;
const BV v7109=x_name; (void)v7109;
const BV v7110=x_sig; (void)v7110;
const BV v7111=x_args; (void)v7111;
const BV v7112=f_simpleCall(v7108, v7109, v7110, v7111); (void)v7112;
return v7112;
}
const BV v7113=x_c; (void)v7113;
const BV v7114=bt("fn:"); (void)v7114;
const BV v7115=x_name; (void)v7115;
const BV v7116=b_concat(v7114,v7115); (void)v7116;
const BV v7117=f_number(v7113, v7116); (void)v7117;
BV x_decl=v7117; (void)x_decl;
const BV v7118=x_decl; (void)v7118;
const BV v7119=b_num("0"); (void)v7119;
const BV v7120=bb(b_cmp(v7118,v7119)!=0); (void)v7120;
if(v7120.i){
const BV v7121=x_c; (void)v7121;
const BV v7122=x_decl; (void)v7122;
const BV v7123=x_args; (void)v7123;
const BV v7124=bt(""); (void)v7124;
const BV v7125=f_declaredCall(v7121, v7122, v7123, v7124); (void)v7125;
return v7125;
}
const BV v7126=x_c; (void)v7126;
const BV v7127=x_name; (void)v7127;
const BV v7128=f_lookup(v7126, v7127); (void)v7128;
const BV v7129=bt(""); (void)v7129;
const BV v7130=bb(b_cmp(v7128,v7129)==0); (void)v7130;
if(v7130.i){
const BV v7131=x_c; (void)v7131;
const BV v7132=bt("unknown function "); (void)v7132;
const BV v7133=x_name; (void)v7133;
const BV v7134=b_concat(v7132,v7133); (void)v7134;
const BV v7135=f_reject(v7131, v7134); (void)v7135;
return v7135;
}
}
const BV v7136=x_c; (void)v7136;
const BV v7137=x_callee; (void)v7137;
const BV v7138=bt(""); (void)v7138;
const BV v7139=f_inferNode(v7136, v7137, v7138); (void)v7139;
BV x_ty=v7139; (void)x_ty;
const BV v7140=x_ty; (void)v7140;
const BV v7141=bt("PyValue"); (void)v7141;
const BV v7142=bb(b_cmp(v7140,v7141)!=0); (void)v7142;
BV v7143=v7142;
if(v7142.i){
const BV v7144=x_ty; (void)v7144;
const BV v7145=f_baseType(v7144); (void)v7145;
const BV v7146=bt("Fn"); (void)v7146;
const BV v7147=bb(b_cmp(v7145,v7146)!=0); (void)v7147;
BV v7148=v7147;
if(!v7147.i){
const BV v7149=x_ty; (void)v7149;
const BV v7150=f_typeCount(v7149); (void)v7150;
const BV v7151=b_num("0"); (void)v7151;
const BV v7152=bb(b_cmp(v7150,v7151)==0); (void)v7152;
v7148=v7152;}
const BV v7153=v7148; (void)v7153;
v7143=v7153;}
const BV v7154=v7143; (void)v7154;
if(v7154.i){
const BV v7155=x_c; (void)v7155;
const BV v7156=x_callee; (void)v7156;
const BV v7157=f_tag(v7155, v7156); (void)v7157;
const BV v7158=bt("NameExpr"); (void)v7158;
const BV v7159=bb(b_cmp(v7157,v7158)==0); (void)v7159;
if(v7159.i){
const BV v7160=x_c; (void)v7160;
const BV v7161=bt("binding "); (void)v7161;
const BV v7162=x_name; (void)v7162;
const BV v7163=b_concat(v7161,v7162); (void)v7163;
const BV v7164=bt(" is not callable"); (void)v7164;
const BV v7165=b_concat(v7163,v7164); (void)v7165;
const BV v7166=f_reject(v7160, v7165); (void)v7166;
return v7166;
}
const BV v7167=x_c; (void)v7167;
const BV v7168=bt("call target must have a function type"); (void)v7168;
const BV v7169=f_reject(v7167, v7168); (void)v7169;
return v7169;
}
const BV v7170=x_c; (void)v7170;
const BV v7171=bt("function"); (void)v7171;
const BV v7172=x_ty; (void)v7172;
const BV v7173=x_args; (void)v7173;
const BV v7174=f_simpleCall(v7170, v7171, v7172, v7173); (void)v7174;
return v7174;
return bi(0);}
BV f_closureType(BV x_c, BV x_n, BV x_expected){
(void)x_c;
(void)x_n;
(void)x_expected;
const BV v7175=x_c; (void)v7175;
const BV v7176=x_n; (void)v7176;
const BV v7177=f_enter(v7175, v7176); (void)v7177;
BV x_inner=v7177; (void)x_inner;
const BV v7178=x_n; (void)v7178;
x_inner=b_with(x_inner,9,v7178);
const BV v7179=bt(""); (void)v7179;
x_inner=b_with(x_inner,5,v7179);
const BV v7180=x_c; (void)v7180;
const BV v7181=x_n; (void)v7181;
const BV v7182=f_tag(v7180, v7181); (void)v7182;
const BV v7183=bt("AsyncExpr"); (void)v7183;
const BV v7184=bb(b_cmp(v7182,v7183)==0); (void)v7184;
BV x_delayed=v7184; (void)x_delayed;
const BV v7185=x_c; (void)v7185;
const BV v7186=x_n; (void)v7186;
const BV v7187=b_num("1"); (void)v7187;
const BV v7188=f_child(v7185, v7186, v7187); (void)v7188;
BV x_body=v7188; (void)x_body;
const BV v7189=bt(""); (void)v7189;
BV x_signature=v7189; (void)x_signature;
const BV v7190=x_delayed; (void)v7190;
if(v7190.i){
const BV v7191=x_c; (void)v7191;
const BV v7192=bt("concurrency"); (void)v7192;
const BV v7193=f_requireEffect(v7191, v7192); (void)v7193;
}else{
const BV v7194=x_c; (void)v7194;
const BV v7195=x_body; (void)v7195;
const BV v7196=f_arity(v7194, v7195); (void)v7196;
BV x_count=v7196; (void)x_count;
const BV v7197=x_expected; (void)v7197;
const BV v7198=bt(""); (void)v7198;
const BV v7199=bb(b_cmp(v7197,v7198)!=0); (void)v7199;
if(v7199.i){
const BV v7200=x_expected; (void)v7200;
const BV v7201=f_baseType(v7200); (void)v7201;
const BV v7202=bt("Fn"); (void)v7202;
const BV v7203=bb(b_cmp(v7201,v7202)!=0); (void)v7203;
BV v7204=v7203;
if(!v7203.i){
const BV v7205=x_expected; (void)v7205;
const BV v7206=f_typeCount(v7205); (void)v7206;
const BV v7207=b_num("0"); (void)v7207;
const BV v7208=bb(b_cmp(v7206,v7207)==0); (void)v7208;
v7204=v7208;}
const BV v7209=v7204; (void)v7209;
if(v7209.i){
const BV v7210=x_c; (void)v7210;
const BV v7211=bt("lambda expected a function type, got "); (void)v7211;
const BV v7212=x_expected; (void)v7212;
const BV v7213=b_concat(v7211,v7212); (void)v7213;
const BV v7214=f_reject(v7210, v7213); (void)v7214;
return v7214;
}
const BV v7215=x_expected; (void)v7215;
const BV v7216=f_typeCount(v7215); (void)v7216;
const BV v7217=x_count; (void)v7217;
const BV v7218=b_num("1"); (void)v7218;
const BV v7219=bi((int32_t)((uint32_t)v7217.i+(uint32_t)v7218.i)); (void)v7219;
const BV v7220=bb(b_cmp(v7216,v7219)!=0); (void)v7220;
if(v7220.i){
const BV v7221=x_c; (void)v7221;
const BV v7222=bt("lambda parameter count does not match expected function type"); (void)v7222;
const BV v7223=f_reject(v7221, v7222); (void)v7223;
return v7223;
}
}
const BV v7225=b_num("0"); (void)v7225;
const BV v7226=x_count; (void)v7226;
for(int v7224=v7225.i;v7224<v7226.i;v7224++){
BV x_i=bi(v7224); (void)x_i;
const BV v7227=x_c; (void)v7227;
const BV v7228=x_body; (void)v7228;
const BV v7229=x_i; (void)v7229;
const BV v7230=f_child(v7227, v7228, v7229); (void)v7230;
BV x_param=v7230; (void)x_param;
const BV v7231=x_c; (void)v7231;
const BV v7232=x_param; (void)v7232;
const BV v7233=b_num("1"); (void)v7233;
const BV v7234=f_atom(v7231, v7232, v7233); (void)v7234;
BV x_name=v7234; (void)x_name;
const BV v7235=x_c; (void)v7235;
const BV v7236=x_param; (void)v7236;
const BV v7237=b_num("2"); (void)v7237;
const BV v7238=f_typeAt(v7235, v7236, v7237); (void)v7238;
BV x_ty=v7238; (void)x_ty;
const BV v7239=x_expected; (void)v7239;
const BV v7240=x_i; (void)v7240;
const BV v7241=f_typeArg(v7239, v7240); (void)v7241;
BV x_hint=v7241; (void)x_hint;
const BV v7242=x_ty; (void)v7242;
const BV v7243=bt(""); (void)v7243;
const BV v7244=bb(b_cmp(v7242,v7243)==0); (void)v7244;
if(v7244.i){
const BV v7245=x_hint; (void)v7245;
x_ty=v7245;
}
const BV v7246=x_ty; (void)v7246;
const BV v7247=bt(""); (void)v7247;
const BV v7248=bb(b_cmp(v7246,v7247)==0); (void)v7248;
if(v7248.i){
const BV v7249=x_c; (void)v7249;
const BV v7250=bt("lambda parameter "); (void)v7250;
const BV v7251=x_name; (void)v7251;
const BV v7252=b_concat(v7250,v7251); (void)v7252;
const BV v7253=bt(" requires a type annotation or function context"); (void)v7253;
const BV v7254=b_concat(v7252,v7253); (void)v7254;
const BV v7255=f_reject(v7249, v7254); (void)v7255;
return v7255;
}
const BV v7256=x_c; (void)v7256;
const BV v7257=x_hint; (void)v7257;
const BV v7258=x_ty; (void)v7258;
const BV v7259=f_requireType(v7256, v7257, v7258); (void)v7259;
const BV v7260=x_inner; (void)v7260;
const BV v7261=x_name; (void)v7261;
const BV v7262=f_lookup(v7260, v7261); (void)v7262;
const BV v7263=bt(""); (void)v7263;
const BV v7264=bb(b_cmp(v7262,v7263)!=0); (void)v7264;
if(v7264.i){
const BV v7265=x_c; (void)v7265;
const BV v7266=bt("duplicate lambda parameter "); (void)v7266;
const BV v7267=x_name; (void)v7267;
const BV v7268=b_concat(v7266,v7267); (void)v7268;
const BV v7269=f_reject(v7265, v7268); (void)v7269;
return v7269;
}
const BV v7270=x_inner; (void)v7270;
const BV v7271=x_name; (void)v7271;
const BV v7272=x_ty; (void)v7272;
const BV v7273=bb(0); (void)v7273;
const BV v7274=f_bind(v7270, v7271, v7272, v7273); (void)v7274;
const BV v7275=x_signature; (void)v7275;
const BV v7276=x_ty; (void)v7276;
const BV v7277=f_appendType(v7275, v7276); (void)v7277;
x_signature=v7277;
}
const BV v7278=x_c; (void)v7278;
const BV v7279=x_n; (void)v7279;
const BV v7280=b_num("2"); (void)v7280;
const BV v7281=f_typeAt(v7278, v7279, v7280); (void)v7281;
x_inner=b_with(x_inner,5,v7281);
const BV v7282=x_expected; (void)v7282;
const BV v7283=x_count; (void)v7283;
const BV v7284=f_typeArg(v7282, v7283); (void)v7284;
BV x_resultHint=v7284; (void)x_resultHint;
const BV v7285=x_inner; (void)v7285;
const BV v7286=b_field(v7285,5); (void)v7286;
const BV v7287=bt(""); (void)v7287;
const BV v7288=bb(b_cmp(v7286,v7287)==0); (void)v7288;
if(v7288.i){
const BV v7289=x_resultHint; (void)v7289;
x_inner=b_with(x_inner,5,v7289);
}
const BV v7290=x_c; (void)v7290;
const BV v7291=x_resultHint; (void)v7291;
const BV v7292=x_inner; (void)v7292;
const BV v7293=b_field(v7292,5); (void)v7293;
const BV v7294=f_requireType(v7290, v7291, v7293); (void)v7294;
const BV v7295=x_c; (void)v7295;
const BV v7296=x_n; (void)v7296;
const BV v7297=b_num("3"); (void)v7297;
const BV v7298=f_child(v7295, v7296, v7297); (void)v7298;
x_body=v7298;
}
const BV v7299=x_inner; (void)v7299;
const BV v7300=x_body; (void)v7300;
const BV v7301=f_checkBlock(v7299, v7300); (void)v7301;
const BV v7302=x_inner; (void)v7302;
const BV v7303=b_field(v7302,5); (void)v7303;
BV x_result=v7303; (void)x_result;
const BV v7304=x_result; (void)v7304;
const BV v7305=bt(""); (void)v7305;
const BV v7306=bb(b_cmp(v7304,v7305)==0); (void)v7306;
if(v7306.i){
const BV v7307=x_c; (void)v7307;
const BV v7308=bt("return"); (void)v7308;
const BV v7309=x_n; (void)v7309;
const BV v7310=b_int_to_text(v7309); (void)v7310;
const BV v7311=b_concat(v7308,v7310); (void)v7311;
const BV v7312=f_fact(v7307, v7311); (void)v7312;
x_result=v7312;
}
const BV v7313=x_result; (void)v7313;
const BV v7314=bt(""); (void)v7314;
const BV v7315=bb(b_cmp(v7313,v7314)==0); (void)v7315;
if(v7315.i){
const BV v7316=bt("Unit"); (void)v7316;
x_result=v7316;
}
const BV v7317=x_delayed; (void)v7317;
if(v7317.i){
const BV v7318=bt("Future"); (void)v7318;
const BV v7319=x_result; (void)v7319;
const BV v7320=f_applied(v7318, v7319); (void)v7320;
return v7320;
}
const BV v7321=bt("Fn"); (void)v7321;
const BV v7322=x_signature; (void)v7322;
const BV v7323=x_result; (void)v7323;
const BV v7324=f_appendType(v7322, v7323); (void)v7324;
const BV v7325=f_applied(v7321, v7324); (void)v7325;
return v7325;
return bi(0);}
BV f_checkPure(BV x_c, BV x_n, BV x_prefix){
(void)x_c;
(void)x_n;
(void)x_prefix;
const BV v7326=x_c; (void)v7326;
const BV v7327=b_field(v7326,0); (void)v7327;
const BV v7328=x_n; (void)v7328;
const BV v7329=b_at(v7327,v7328); (void)v7329;
const BV v7330=bt("("); (void)v7330;
const BV v7331=bb(b_cmp(v7329,v7330)!=0); (void)v7331;
BV v7332=v7331;
if(!v7331.i){
const BV v7333=x_c; (void)v7333;
const BV v7334=b_field(v7333,3); (void)v7334;
const BV v7335=bt("!"); (void)v7335;
const BV v7336=b_at(v7334,v7335); (void)v7336;
const BV v7337=bt(""); (void)v7337;
const BV v7338=bb(b_cmp(v7336,v7337)!=0); (void)v7338;
v7332=v7338;}
const BV v7339=v7332; (void)v7339;
if(v7339.i){
return bi(0);
}
const BV v7340=x_c; (void)v7340;
const BV v7341=x_n; (void)v7341;
const BV v7342=f_tag(v7340, v7341); (void)v7342;
BV x_kind=v7342; (void)x_kind;
const BV v7343=bt("comptime expression must be pure: "); (void)v7343;
const BV v7344=x_prefix; (void)v7344;
const BV v7345=b_concat(v7343,v7344); (void)v7345;
BV x_msg=v7345; (void)x_msg;
const BV v7346=x_kind; (void)v7346;
const BV v7347=bt("SpawnStmt"); (void)v7347;
const BV v7348=bb(b_cmp(v7346,v7347)==0); (void)v7348;
BV v7349=v7348;
if(!v7348.i){
const BV v7350=x_kind; (void)v7350;
const BV v7351=bt("SelectStmt"); (void)v7351;
const BV v7352=bb(b_cmp(v7350,v7351)==0); (void)v7352;
v7349=v7352;}
const BV v7353=v7349; (void)v7353;
BV v7354=v7353;
if(!v7353.i){
const BV v7355=x_kind; (void)v7355;
const BV v7356=bt("AsyncExpr"); (void)v7356;
const BV v7357=bb(b_cmp(v7355,v7356)==0); (void)v7357;
v7354=v7357;}
const BV v7358=v7354; (void)v7358;
BV v7359=v7358;
if(!v7358.i){
const BV v7360=x_kind; (void)v7360;
const BV v7361=bt("AwaitExpr"); (void)v7361;
const BV v7362=bb(b_cmp(v7360,v7361)==0); (void)v7362;
v7359=v7362;}
const BV v7363=v7359; (void)v7363;
if(v7363.i){
const BV v7364=x_c; (void)v7364;
const BV v7365=x_msg; (void)v7365;
const BV v7366=x_kind; (void)v7366;
const BV v7367=b_concat(v7365,v7366); (void)v7367;
const BV v7368=bt(" is not allowed at compile time"); (void)v7368;
const BV v7369=b_concat(v7367,v7368); (void)v7369;
const BV v7370=f_reject(v7364, v7369); (void)v7370;
}
const BV v7371=x_c; (void)v7371;
const BV v7372=x_n; (void)v7372;
const BV v7373=b_num("1"); (void)v7373;
const BV v7374=f_child(v7371, v7372, v7373); (void)v7374;
BV x_callee=v7374; (void)x_callee;
const BV v7375=x_kind; (void)v7375;
const BV v7376=bt("NameExpr"); (void)v7376;
const BV v7377=bb(b_cmp(v7375,v7376)==0); (void)v7377;
BV v7378=v7377;
if(v7377.i){
const BV v7379=x_c; (void)v7379;
const BV v7380=bt("py:"); (void)v7380;
const BV v7381=x_c; (void)v7381;
const BV v7382=b_field(v7381,0); (void)v7382;
const BV v7383=x_callee; (void)v7383;
const BV v7384=b_at(v7382,v7383); (void)v7384;
const BV v7385=b_concat(v7380,v7384); (void)v7385;
const BV v7386=f_number(v7379, v7385); (void)v7386;
const BV v7387=b_num("0"); (void)v7387;
const BV v7388=bb(b_cmp(v7386,v7387)!=0); (void)v7388;
v7378=v7388;}
const BV v7389=v7378; (void)v7389;
if(v7389.i){
const BV v7390=x_c; (void)v7390;
const BV v7391=x_msg; (void)v7391;
const BV v7392=bt("python import "); (void)v7392;
const BV v7393=b_concat(v7391,v7392); (void)v7393;
const BV v7394=x_c; (void)v7394;
const BV v7395=b_field(v7394,0); (void)v7395;
const BV v7396=x_callee; (void)v7396;
const BV v7397=b_at(v7395,v7396); (void)v7397;
const BV v7398=b_concat(v7393,v7397); (void)v7398;
const BV v7399=bt(" cannot run at compile time"); (void)v7399;
const BV v7400=b_concat(v7398,v7399); (void)v7400;
const BV v7401=f_reject(v7390, v7400); (void)v7401;
}
const BV v7402=x_kind; (void)v7402;
const BV v7403=bt("CallExpr"); (void)v7403;
const BV v7404=bb(b_cmp(v7402,v7403)==0); (void)v7404;
BV v7405=v7404;
if(v7404.i){
const BV v7406=x_c; (void)v7406;
const BV v7407=x_callee; (void)v7407;
const BV v7408=f_tag(v7406, v7407); (void)v7408;
const BV v7409=bt("NameExpr"); (void)v7409;
const BV v7410=bb(b_cmp(v7408,v7409)==0); (void)v7410;
BV v7411=v7410;
if(!v7410.i){
const BV v7412=x_c; (void)v7412;
const BV v7413=x_callee; (void)v7413;
const BV v7414=f_tag(v7412, v7413); (void)v7414;
const BV v7415=bt("FieldExpr"); (void)v7415;
const BV v7416=bb(b_cmp(v7414,v7415)==0); (void)v7416;
v7411=v7416;}
const BV v7417=v7411; (void)v7417;
v7405=v7417;}
const BV v7418=v7405; (void)v7418;
if(v7418.i){
const BV v7419=x_c; (void)v7419;
const BV v7420=x_callee; (void)v7420;
const BV v7421=b_num("1"); (void)v7421;
const BV v7422=f_atom(v7419, v7420, v7421); (void)v7422;
BV x_name=v7422; (void)x_name;
const BV v7423=x_c; (void)v7423;
const BV v7424=bt("fn:"); (void)v7424;
const BV v7425=x_name; (void)v7425;
const BV v7426=b_concat(v7424,v7425); (void)v7426;
const BV v7427=f_number(v7423, v7426); (void)v7427;
BV x_decl=v7427; (void)x_decl;
const BV v7428=x_c; (void)v7428;
const BV v7429=x_callee; (void)v7429;
const BV v7430=f_tag(v7428, v7429); (void)v7430;
const BV v7431=bt("FieldExpr"); (void)v7431;
const BV v7432=bb(b_cmp(v7430,v7431)==0); (void)v7432;
if(v7432.i){
const BV v7433=x_c; (void)v7433;
const BV v7434=x_callee; (void)v7434;
const BV v7435=b_num("2"); (void)v7435;
const BV v7436=f_atom(v7433, v7434, v7435); (void)v7436;
x_name=v7436;
const BV v7437=x_c; (void)v7437;
const BV v7438=bt("pureMethod:"); (void)v7438;
const BV v7439=x_name; (void)v7439;
const BV v7440=b_concat(v7438,v7439); (void)v7440;
const BV v7441=f_number(v7437, v7440); (void)v7441;
x_decl=v7441;
}else{
const BV v7442=x_name; (void)v7442;
const BV v7443=f_effectOf(v7442); (void)v7443;
const BV v7444=bt(""); (void)v7444;
const BV v7445=bb(b_cmp(v7443,v7444)!=0); (void)v7445;
BV v7446=v7445;
if(!v7445.i){
const BV v7447=bt(" now_ms sleep_ms env_get tcp_listen tcp_listener_port tcp_accept tcp_connect tcp_read tcp_write tcp_read_bytes tcp_write_bytes tcp_close mutex file_cap program_args py_int py_float py_bool py_text py_len py_from "); (void)v7447;
const BV v7448=bt(" "); (void)v7448;
const BV v7449=x_name; (void)v7449;
const BV v7450=b_concat(v7448,v7449); (void)v7450;
const BV v7451=bt(" "); (void)v7451;
const BV v7452=b_concat(v7450,v7451); (void)v7452;
const BV v7453=b_text_contains(v7447, v7452); (void)v7453;
v7446=v7453;}
const BV v7454=v7446; (void)v7454;
if(v7454.i){
const BV v7455=x_c; (void)v7455;
const BV v7456=x_msg; (void)v7456;
const BV v7457=bt("builtin "); (void)v7457;
const BV v7458=b_concat(v7456,v7457); (void)v7458;
const BV v7459=x_name; (void)v7459;
const BV v7460=b_concat(v7458,v7459); (void)v7460;
const BV v7461=bt(" has side effects"); (void)v7461;
const BV v7462=b_concat(v7460,v7461); (void)v7462;
const BV v7463=f_reject(v7455, v7462); (void)v7463;
}
const BV v7464=x_c; (void)v7464;
const BV v7465=x_decl; (void)v7465;
const BV v7466=f_tag(v7464, v7465); (void)v7466;
const BV v7467=bt("ExternDecl"); (void)v7467;
const BV v7468=bb(b_cmp(v7466,v7467)==0); (void)v7468;
if(v7468.i){
const BV v7469=x_c; (void)v7469;
const BV v7470=x_msg; (void)v7470;
const BV v7471=bt("extern function "); (void)v7471;
const BV v7472=b_concat(v7470,v7471); (void)v7472;
const BV v7473=x_name; (void)v7473;
const BV v7474=b_concat(v7472,v7473); (void)v7474;
const BV v7475=bt(" cannot run at compile time"); (void)v7475;
const BV v7476=b_concat(v7474,v7475); (void)v7476;
const BV v7477=f_reject(v7469, v7476); (void)v7477;
}
}
const BV v7478=bt("visiting"); (void)v7478;
const BV v7479=x_decl; (void)v7479;
const BV v7480=b_int_to_text(v7479); (void)v7480;
const BV v7481=b_concat(v7478,v7480); (void)v7481;
BV x_key=v7481; (void)x_key;
const BV v7482=x_decl; (void)v7482;
const BV v7483=b_num("0"); (void)v7483;
const BV v7484=bb(b_cmp(v7482,v7483)!=0); (void)v7484;
BV v7485=v7484;
if(v7484.i){
const BV v7486=x_c; (void)v7486;
const BV v7487=x_key; (void)v7487;
const BV v7488=f_number(v7486, v7487); (void)v7488;
const BV v7489=b_num("0"); (void)v7489;
const BV v7490=bb(b_cmp(v7488,v7489)==0); (void)v7490;
v7485=v7490;}
const BV v7491=v7485; (void)v7491;
if(v7491.i){
const BV v7492=x_c; (void)v7492;
const BV v7493=x_key; (void)v7493;
const BV v7494=b_num("1"); (void)v7494;
const BV v7495=f_mark(v7492, v7493, v7494); (void)v7495;
const BV v7496=x_c; (void)v7496;
const BV v7497=x_c; (void)v7497;
const BV v7498=x_decl; (void)v7498;
const BV v7499=b_num("4"); (void)v7499;
const BV v7500=f_child(v7497, v7498, v7499); (void)v7500;
const BV v7501=x_prefix; (void)v7501;
const BV v7502=x_name; (void)v7502;
const BV v7503=b_concat(v7501,v7502); (void)v7503;
const BV v7504=bt(": "); (void)v7504;
const BV v7505=b_concat(v7503,v7504); (void)v7505;
const BV v7506=f_checkPure(v7496, v7500, v7505); (void)v7506;
const BV v7507=x_c; (void)v7507;
const BV v7508=x_key; (void)v7508;
const BV v7509=b_num("0"); (void)v7509;
const BV v7510=f_mark(v7507, v7508, v7509); (void)v7510;
}
}
const BV v7511=x_c; (void)v7511;
const BV v7512=x_n; (void)v7512;
const BV v7513=b_num("0"); (void)v7513;
const BV v7514=f_child(v7511, v7512, v7513); (void)v7514;
BV x_k=v7514; (void)x_k;
for(;;){
const BV v7515=x_k; (void)v7515;
const BV v7516=b_num("0"); (void)v7516;
const BV v7517=bb(b_cmp(v7515,v7516)!=0); (void)v7517;
if(!v7517.i)break;
const BV v7518=x_c; (void)v7518;
const BV v7519=x_k; (void)v7519;
const BV v7520=x_prefix; (void)v7520;
const BV v7521=f_checkPure(v7518, v7519, v7520); (void)v7521;
const BV v7522=x_c; (void)v7522;
const BV v7523=x_k; (void)v7523;
const BV v7524=f_sibling(v7522, v7523); (void)v7524;
x_k=v7524;
}
return bi(0);}
BV f_moveKey(BV x_c, BV x_key){
(void)x_c;
(void)x_key;
const BV v7525=x_c; (void)v7525;
const BV v7526=bt("tracked"); (void)v7526;
const BV v7527=x_key; (void)v7527;
const BV v7528=b_concat(v7526,v7527); (void)v7528;
const BV v7529=f_number(v7525, v7528); (void)v7529;
const BV v7530=b_num("0"); (void)v7530;
const BV v7531=bb(b_cmp(v7529,v7530)==0); (void)v7531;
if(v7531.i){
const BV v7532=x_c; (void)v7532;
const BV v7533=bt("moves"); (void)v7533;
const BV v7534=f_number(v7532, v7533); (void)v7534;
const BV v7535=b_num("1"); (void)v7535;
const BV v7536=bi((int32_t)((uint32_t)v7534.i+(uint32_t)v7535.i)); (void)v7536;
BV x_count=v7536; (void)x_count;
const BV v7537=x_c; (void)v7537;
const BV v7538=bt("moves"); (void)v7538;
const BV v7539=x_count; (void)v7539;
const BV v7540=f_mark(v7537, v7538, v7539); (void)v7540;
const BV v7541=x_c; (void)v7541;
const BV v7542=bt("tracked"); (void)v7542;
const BV v7543=x_key; (void)v7543;
const BV v7544=b_concat(v7542,v7543); (void)v7544;
const BV v7545=b_num("1"); (void)v7545;
const BV v7546=f_mark(v7541, v7544, v7545); (void)v7546;
const BV v7547=x_c; (void)v7547;
const BV v7548=bt("move"); (void)v7548;
const BV v7549=x_count; (void)v7549;
const BV v7550=b_int_to_text(v7549); (void)v7550;
const BV v7551=b_concat(v7548,v7550); (void)v7551;
const BV v7552=x_key; (void)v7552;
const BV v7553=f_save(v7547, v7551, v7552); (void)v7553;
}
const BV v7554=x_c; (void)v7554;
const BV v7555=bt("moved"); (void)v7555;
const BV v7556=x_key; (void)v7556;
const BV v7557=b_concat(v7555,v7556); (void)v7557;
const BV v7558=b_num("1"); (void)v7558;
const BV v7559=f_mark(v7554, v7557, v7558); (void)v7559;
return bi(0);}
BV f_snapshotMoves(BV x_c){
(void)x_c;
const BV v7560=b_map(); (void)v7560;
const BV v7561=bt(""); (void)v7561;
const BV v7562=bb(0); (void)v7562;
b_put(v7560,v7561,v7562);
BV x_initial=v7560; (void)x_initial;
const BV v7564=b_num("0"); (void)v7564;
const BV v7565=x_c; (void)v7565;
const BV v7566=bt("moves"); (void)v7566;
const BV v7567=f_number(v7565, v7566); (void)v7567;
for(int v7563=v7564.i;v7563<v7567.i;v7563++){
BV x_i=bi(v7563); (void)x_i;
const BV v7568=bt("moved"); (void)v7568;
const BV v7569=x_c; (void)v7569;
const BV v7570=bt("move"); (void)v7570;
const BV v7571=x_i; (void)v7571;
const BV v7572=b_num("1"); (void)v7572;
const BV v7573=bi((int32_t)((uint32_t)v7571.i+(uint32_t)v7572.i)); (void)v7573;
const BV v7574=b_int_to_text(v7573); (void)v7574;
const BV v7575=b_concat(v7570,v7574); (void)v7575;
const BV v7576=f_fact(v7569, v7575); (void)v7576;
const BV v7577=b_concat(v7568,v7576); (void)v7577;
BV x_key=v7577; (void)x_key;
const BV v7578=x_c; (void)v7578;
const BV v7579=x_key; (void)v7579;
const BV v7580=f_number(v7578, v7579); (void)v7580;
const BV v7581=b_num("0"); (void)v7581;
const BV v7582=bb(b_cmp(v7580,v7581)!=0); (void)v7582;
if(v7582.i){
const BV v7583=x_initial; (void)v7583;
const BV v7584=x_key; (void)v7584;
const BV v7585=bb(1); (void)v7585;
b_put(v7583,v7584,v7585);
}
}
BV v7586=b_group(B_RECORD,2);
const BV v7587=x_initial; (void)v7587;
v7586.items[0]=v7587;
const BV v7588=b_map(); (void)v7588;
const BV v7589=bt(""); (void)v7589;
const BV v7590=bb(0); (void)v7590;
b_put(v7588,v7589,v7590);
v7586.items[1]=v7588;
const BV v7591=v7586; (void)v7591;
return v7591;
return bi(0);}
BV f_parkMoves(BV x_c, BV x_state){
(void)x_c;
(void)x_state;
const BV v7592=x_state; (void)v7592;
const BV v7593=b_field(v7592,1); (void)v7593;
BV x_merged=v7593; (void)x_merged;
const BV v7595=b_num("0"); (void)v7595;
const BV v7596=x_c; (void)v7596;
const BV v7597=bt("moves"); (void)v7597;
const BV v7598=f_number(v7596, v7597); (void)v7598;
for(int v7594=v7595.i;v7594<v7598.i;v7594++){
BV x_i=bi(v7594); (void)x_i;
const BV v7599=bt("moved"); (void)v7599;
const BV v7600=x_c; (void)v7600;
const BV v7601=bt("move"); (void)v7601;
const BV v7602=x_i; (void)v7602;
const BV v7603=b_num("1"); (void)v7603;
const BV v7604=bi((int32_t)((uint32_t)v7602.i+(uint32_t)v7603.i)); (void)v7604;
const BV v7605=b_int_to_text(v7604); (void)v7605;
const BV v7606=b_concat(v7601,v7605); (void)v7606;
const BV v7607=f_fact(v7600, v7606); (void)v7607;
const BV v7608=b_concat(v7599,v7607); (void)v7608;
BV x_key=v7608; (void)x_key;
const BV v7609=x_c; (void)v7609;
const BV v7610=x_key; (void)v7610;
const BV v7611=f_number(v7609, v7610); (void)v7611;
const BV v7612=b_num("0"); (void)v7612;
const BV v7613=bb(b_cmp(v7611,v7612)!=0); (void)v7613;
if(v7613.i){
const BV v7614=x_merged; (void)v7614;
const BV v7615=x_key; (void)v7615;
const BV v7616=bb(1); (void)v7616;
b_put(v7614,v7615,v7616);
}
const BV v7617=x_state; (void)v7617;
const BV v7618=b_field(v7617,0); (void)v7618;
const BV v7619=x_key; (void)v7619;
const BV v7620=b_map_contains(v7618, v7619); (void)v7620;
if(v7620.i){
const BV v7621=x_c; (void)v7621;
const BV v7622=x_key; (void)v7622;
const BV v7623=b_num("1"); (void)v7623;
const BV v7624=f_mark(v7621, v7622, v7623); (void)v7624;
}else{
const BV v7625=x_c; (void)v7625;
const BV v7626=x_key; (void)v7626;
const BV v7627=b_num("0"); (void)v7627;
const BV v7628=f_mark(v7625, v7626, v7627); (void)v7628;
}
}
return bi(0);}
BV f_joinMoves(BV x_c, BV x_state){
(void)x_c;
(void)x_state;
const BV v7630=b_num("0"); (void)v7630;
const BV v7631=x_c; (void)v7631;
const BV v7632=bt("moves"); (void)v7632;
const BV v7633=f_number(v7631, v7632); (void)v7633;
for(int v7629=v7630.i;v7629<v7633.i;v7629++){
BV x_i=bi(v7629); (void)x_i;
const BV v7634=bt("moved"); (void)v7634;
const BV v7635=x_c; (void)v7635;
const BV v7636=bt("move"); (void)v7636;
const BV v7637=x_i; (void)v7637;
const BV v7638=b_num("1"); (void)v7638;
const BV v7639=bi((int32_t)((uint32_t)v7637.i+(uint32_t)v7638.i)); (void)v7639;
const BV v7640=b_int_to_text(v7639); (void)v7640;
const BV v7641=b_concat(v7636,v7640); (void)v7641;
const BV v7642=f_fact(v7635, v7641); (void)v7642;
const BV v7643=b_concat(v7634,v7642); (void)v7643;
BV x_key=v7643; (void)x_key;
const BV v7644=x_state; (void)v7644;
const BV v7645=b_field(v7644,1); (void)v7645;
const BV v7646=x_key; (void)v7646;
const BV v7647=b_map_contains(v7645, v7646); (void)v7647;
if(v7647.i){
const BV v7648=x_c; (void)v7648;
const BV v7649=x_key; (void)v7649;
const BV v7650=b_num("1"); (void)v7650;
const BV v7651=f_mark(v7648, v7649, v7650); (void)v7651;
}else{
const BV v7652=x_c; (void)v7652;
const BV v7653=x_key; (void)v7653;
const BV v7654=b_num("0"); (void)v7654;
const BV v7655=f_mark(v7652, v7653, v7654); (void)v7655;
}
}
return bi(0);}
BV f_checkMatch(BV x_c, BV x_n, BV x_expr){
(void)x_c;
(void)x_n;
(void)x_expr;
const BV v7656=x_c; (void)v7656;
const BV v7657=x_c; (void)v7657;
const BV v7658=x_n; (void)v7658;
const BV v7659=b_num("1"); (void)v7659;
const BV v7660=f_child(v7657, v7658, v7659); (void)v7660;
const BV v7661=bt(""); (void)v7661;
const BV v7662=f_inferNode(v7656, v7660, v7661); (void)v7662;
BV x_ty=v7662; (void)x_ty;
const BV v7663=x_ty; (void)v7663;
const BV v7664=f_baseType(v7663); (void)v7664;
BV x_name=v7664; (void)x_name;
const BV v7665=x_c; (void)v7665;
const BV v7666=bt("enum:"); (void)v7666;
const BV v7667=x_name; (void)v7667;
const BV v7668=b_concat(v7666,v7667); (void)v7668;
const BV v7669=f_number(v7665, v7668); (void)v7669;
BV x_decl=v7669; (void)x_decl;
const BV v7670=x_decl; (void)v7670;
const BV v7671=b_num("0"); (void)v7671;
const BV v7672=bb(b_cmp(v7670,v7671)==0); (void)v7672;
if(v7672.i){
const BV v7673=x_expr; (void)v7673;
if(v7673.i){
const BV v7674=x_c; (void)v7674;
const BV v7675=bt("match expression subject must have an enum type"); (void)v7675;
const BV v7676=f_reject(v7674, v7675); (void)v7676;
return v7676;
}
const BV v7677=x_c; (void)v7677;
const BV v7678=bt("match subject must have an enum type"); (void)v7678;
const BV v7679=f_reject(v7677, v7678); (void)v7679;
return v7679;
}
const BV v7680=x_c; (void)v7680;
const BV v7681=x_decl; (void)v7681;
const BV v7682=b_num("2"); (void)v7682;
const BV v7683=f_child(v7680, v7681, v7682); (void)v7683;
BV x_variants=v7683; (void)x_variants;
const BV v7684=x_c; (void)v7684;
const BV v7685=x_n; (void)v7685;
const BV v7686=b_num("2"); (void)v7686;
const BV v7687=f_child(v7684, v7685, v7686); (void)v7687;
BV x_arms=v7687; (void)x_arms;
const BV v7688=x_c; (void)v7688;
const BV v7689=x_n; (void)v7689;
const BV v7690=b_num("3"); (void)v7690;
const BV v7691=f_child(v7688, v7689, v7690); (void)v7691;
BV x_bindings=v7691; (void)x_bindings;
const BV v7692=bt("arm"); (void)v7692;
const BV v7693=x_n; (void)v7693;
const BV v7694=b_int_to_text(v7693); (void)v7694;
const BV v7695=b_concat(v7692,v7694); (void)v7695;
const BV v7696=bt(":"); (void)v7696;
const BV v7697=b_concat(v7695,v7696); (void)v7697;
BV x_prefix=v7697; (void)x_prefix;
const BV v7698=bb(0); (void)v7698;
BV x_wildcard=v7698; (void)x_wildcard;
const BV v7699=bt(""); (void)v7699;
BV x_duplicate=v7699; (void)x_duplicate;
const BV v7700=bt(""); (void)v7700;
BV x_missing=v7700; (void)x_missing;
const BV v7702=b_num("0"); (void)v7702;
const BV v7703=x_c; (void)v7703;
const BV v7704=x_arms; (void)v7704;
const BV v7705=f_arity(v7703, v7704); (void)v7705;
for(int v7701=v7702.i;v7701<v7705.i;v7701++){
BV x_i=bi(v7701); (void)x_i;
const BV v7706=x_c; (void)v7706;
const BV v7707=x_arms; (void)v7707;
const BV v7708=x_i; (void)v7708;
const BV v7709=f_child(v7706, v7707, v7708); (void)v7709;
BV x_arm=v7709; (void)x_arm;
const BV v7710=x_c; (void)v7710;
const BV v7711=x_arm; (void)v7711;
const BV v7712=b_num("1"); (void)v7712;
const BV v7713=f_atom(v7710, v7711, v7712); (void)v7713;
BV x_variant=v7713; (void)x_variant;
const BV v7714=x_variant; (void)v7714;
const BV v7715=bt("_"); (void)v7715;
const BV v7716=bb(b_cmp(v7714,v7715)==0); (void)v7716;
BV v7717=v7716;
if(!v7716.i){
const BV v7718=x_c; (void)v7718;
const BV v7719=x_arm; (void)v7719;
const BV v7720=f_tag(v7718, v7719); (void)v7720;
const BV v7721=bt("_"); (void)v7721;
const BV v7722=bb(b_cmp(v7720,v7721)==0); (void)v7722;
v7717=v7722;}
const BV v7723=v7717; (void)v7723;
if(v7723.i){
const BV v7724=x_wildcard; (void)v7724;
if(v7724.i){
const BV v7725=x_duplicate; (void)v7725;
const BV v7726=bt("_"); (void)v7726;
const BV v7727=f_appendType(v7725, v7726); (void)v7727;
x_duplicate=v7727;
}
const BV v7728=bb(1); (void)v7728;
x_wildcard=v7728;
}else{
const BV v7729=x_c; (void)v7729;
const BV v7730=x_variants; (void)v7730;
const BV v7731=x_variant; (void)v7731;
const BV v7732=f_findItem(v7729, v7730, v7731); (void)v7732;
BV x_item=v7732; (void)x_item;
const BV v7733=x_item; (void)v7733;
const BV v7734=b_num("0"); (void)v7734;
const BV v7735=bb(b_cmp(v7733,v7734)==0); (void)v7735;
if(v7735.i){
const BV v7736=x_c; (void)v7736;
const BV v7737=bt("unknown enum variant "); (void)v7737;
const BV v7738=x_variant; (void)v7738;
const BV v7739=b_concat(v7737,v7738); (void)v7739;
const BV v7740=f_reject(v7736, v7739); (void)v7740;
return v7740;
}
const BV v7741=x_wildcard; (void)v7741;
BV v7742=v7741;
if(!v7741.i){
const BV v7743=x_c; (void)v7743;
const BV v7744=x_prefix; (void)v7744;
const BV v7745=x_variant; (void)v7745;
const BV v7746=b_concat(v7744,v7745); (void)v7746;
const BV v7747=f_number(v7743, v7746); (void)v7747;
const BV v7748=b_num("0"); (void)v7748;
const BV v7749=bb(b_cmp(v7747,v7748)!=0); (void)v7749;
v7742=v7749;}
const BV v7750=v7742; (void)v7750;
if(v7750.i){
const BV v7751=x_duplicate; (void)v7751;
const BV v7752=x_variant; (void)v7752;
const BV v7753=f_appendType(v7751, v7752); (void)v7753;
x_duplicate=v7753;
}
const BV v7754=x_c; (void)v7754;
const BV v7755=x_prefix; (void)v7755;
const BV v7756=x_variant; (void)v7756;
const BV v7757=b_concat(v7755,v7756); (void)v7757;
const BV v7758=b_num("1"); (void)v7758;
const BV v7759=f_mark(v7754, v7757, v7758); (void)v7759;
const BV v7760=x_c; (void)v7760;
const BV v7761=x_c; (void)v7761;
const BV v7762=x_item; (void)v7762;
const BV v7763=b_num("2"); (void)v7763;
const BV v7764=f_child(v7761, v7762, v7763); (void)v7764;
const BV v7765=f_arity(v7760, v7764); (void)v7765;
BV x_want=v7765; (void)x_want;
const BV v7766=x_c; (void)v7766;
const BV v7767=x_c; (void)v7767;
const BV v7768=x_bindings; (void)v7768;
const BV v7769=x_i; (void)v7769;
const BV v7770=f_child(v7767, v7768, v7769); (void)v7770;
const BV v7771=f_arity(v7766, v7770); (void)v7771;
BV x_got=v7771; (void)x_got;
const BV v7772=x_want; (void)v7772;
const BV v7773=x_got; (void)v7773;
const BV v7774=bb(b_cmp(v7772,v7773)!=0); (void)v7774;
if(v7774.i){
const BV v7775=x_c; (void)v7775;
const BV v7776=bt("pattern "); (void)v7776;
const BV v7777=x_variant; (void)v7777;
const BV v7778=b_concat(v7776,v7777); (void)v7778;
const BV v7779=bt(" expects "); (void)v7779;
const BV v7780=b_concat(v7778,v7779); (void)v7780;
const BV v7781=x_want; (void)v7781;
const BV v7782=b_int_to_text(v7781); (void)v7782;
const BV v7783=b_concat(v7780,v7782); (void)v7783;
const BV v7784=bt(" bindings, got "); (void)v7784;
const BV v7785=b_concat(v7783,v7784); (void)v7785;
const BV v7786=x_got; (void)v7786;
const BV v7787=b_int_to_text(v7786); (void)v7787;
const BV v7788=b_concat(v7785,v7787); (void)v7788;
const BV v7789=f_reject(v7775, v7788); (void)v7789;
return v7789;
}
}
}
const BV v7790=x_wildcard; (void)v7790;
const BV v7791=bb(!v7790.i); (void)v7791;
if(v7791.i){
const BV v7792=x_c; (void)v7792;
const BV v7793=x_variants; (void)v7793;
const BV v7794=b_num("0"); (void)v7794;
const BV v7795=f_child(v7792, v7793, v7794); (void)v7795;
BV x_item=v7795; (void)x_item;
for(;;){
const BV v7796=x_item; (void)v7796;
const BV v7797=b_num("0"); (void)v7797;
const BV v7798=bb(b_cmp(v7796,v7797)!=0); (void)v7798;
if(!v7798.i)break;
const BV v7799=x_c; (void)v7799;
const BV v7800=x_item; (void)v7800;
const BV v7801=b_num("1"); (void)v7801;
const BV v7802=f_atom(v7799, v7800, v7801); (void)v7802;
BV x_variant=v7802; (void)x_variant;
const BV v7803=x_c; (void)v7803;
const BV v7804=x_prefix; (void)v7804;
const BV v7805=x_variant; (void)v7805;
const BV v7806=b_concat(v7804,v7805); (void)v7806;
const BV v7807=f_number(v7803, v7806); (void)v7807;
const BV v7808=b_num("0"); (void)v7808;
const BV v7809=bb(b_cmp(v7807,v7808)==0); (void)v7809;
if(v7809.i){
const BV v7810=x_missing; (void)v7810;
const BV v7811=x_variant; (void)v7811;
const BV v7812=f_appendType(v7810, v7811); (void)v7812;
x_missing=v7812;
}
const BV v7813=x_c; (void)v7813;
const BV v7814=x_item; (void)v7814;
const BV v7815=f_sibling(v7813, v7814); (void)v7815;
x_item=v7815;
}
}
const BV v7816=x_missing; (void)v7816;
const BV v7817=bt(""); (void)v7817;
const BV v7818=bb(b_cmp(v7816,v7817)!=0); (void)v7818;
if(v7818.i){
const BV v7819=x_c; (void)v7819;
const BV v7820=bt("non-exhaustive match, missing: "); (void)v7820;
const BV v7821=x_missing; (void)v7821;
const BV v7822=b_concat(v7820,v7821); (void)v7822;
const BV v7823=f_reject(v7819, v7822); (void)v7823;
return v7823;
}
const BV v7824=x_duplicate; (void)v7824;
const BV v7825=bt(""); (void)v7825;
const BV v7826=bb(b_cmp(v7824,v7825)!=0); (void)v7826;
if(v7826.i){
const BV v7827=x_c; (void)v7827;
const BV v7828=bt("duplicate or unreachable match arm: "); (void)v7828;
const BV v7829=x_duplicate; (void)v7829;
const BV v7830=b_concat(v7828,v7829); (void)v7830;
const BV v7831=f_reject(v7827, v7830); (void)v7831;
return v7831;
}
const BV v7832=x_c; (void)v7832;
const BV v7833=x_decl; (void)v7833;
const BV v7834=x_ty; (void)v7834;
const BV v7835=f_specialize(v7832, v7833, v7834); (void)v7835;
BV x_mapping=v7835; (void)x_mapping;
const BV v7836=bt(""); (void)v7836;
BV x_result=v7836; (void)x_result;
const BV v7837=x_c; (void)v7837;
const BV v7838=f_snapshotMoves(v7837); (void)v7838;
BV x_start=v7838; (void)x_start;
const BV v7840=b_num("0"); (void)v7840;
const BV v7841=x_c; (void)v7841;
const BV v7842=x_arms; (void)v7842;
const BV v7843=f_arity(v7841, v7842); (void)v7843;
for(int v7839=v7840.i;v7839<v7843.i;v7839++){
BV x_i=bi(v7839); (void)x_i;
const BV v7844=x_c; (void)v7844;
const BV v7845=x_arms; (void)v7845;
const BV v7846=x_i; (void)v7846;
const BV v7847=f_child(v7844, v7845, v7846); (void)v7847;
BV x_arm=v7847; (void)x_arm;
const BV v7848=x_c; (void)v7848;
const BV v7849=x_arm; (void)v7849;
const BV v7850=f_tag(v7848, v7849); (void)v7850;
BV x_owner=v7850; (void)x_owner;
const BV v7851=x_c; (void)v7851;
const BV v7852=x_arm; (void)v7852;
const BV v7853=b_num("1"); (void)v7853;
const BV v7854=f_atom(v7851, v7852, v7853); (void)v7854;
BV x_variant=v7854; (void)x_variant;
const BV v7855=x_c; (void)v7855;
const BV v7856=x_arm; (void)v7856;
const BV v7857=f_enter(v7855, v7856); (void)v7857;
BV x_inner=v7857; (void)x_inner;
const BV v7858=x_c; (void)v7858;
const BV v7859=x_arm; (void)v7859;
const BV v7860=b_num("2"); (void)v7860;
const BV v7861=f_child(v7858, v7859, v7860); (void)v7861;
BV x_body=v7861; (void)x_body;
const BV v7862=x_owner; (void)v7862;
const BV v7863=bt("_"); (void)v7863;
const BV v7864=bb(b_cmp(v7862,v7863)!=0); (void)v7864;
BV v7865=v7864;
if(v7864.i){
const BV v7866=x_variant; (void)v7866;
const BV v7867=bt("_"); (void)v7867;
const BV v7868=bb(b_cmp(v7866,v7867)!=0); (void)v7868;
v7865=v7868;}
const BV v7869=v7865; (void)v7869;
if(v7869.i){
const BV v7870=x_owner; (void)v7870;
const BV v7871=x_name; (void)v7871;
const BV v7872=bb(b_cmp(v7870,v7871)!=0); (void)v7872;
if(v7872.i){
const BV v7873=x_expr; (void)v7873;
if(v7873.i){
const BV v7874=x_c; (void)v7874;
const BV v7875=bt("invalid match expression arm "); (void)v7875;
const BV v7876=x_owner; (void)v7876;
const BV v7877=b_concat(v7875,v7876); (void)v7877;
const BV v7878=bt("."); (void)v7878;
const BV v7879=b_concat(v7877,v7878); (void)v7879;
const BV v7880=x_variant; (void)v7880;
const BV v7881=b_concat(v7879,v7880); (void)v7881;
const BV v7882=f_reject(v7874, v7881); (void)v7882;
return v7882;
}
const BV v7883=x_c; (void)v7883;
const BV v7884=bt("match arm uses "); (void)v7884;
const BV v7885=x_owner; (void)v7885;
const BV v7886=b_concat(v7884,v7885); (void)v7886;
const BV v7887=bt(", expected "); (void)v7887;
const BV v7888=b_concat(v7886,v7887); (void)v7888;
const BV v7889=x_name; (void)v7889;
const BV v7890=b_concat(v7888,v7889); (void)v7890;
const BV v7891=f_reject(v7883, v7890); (void)v7891;
return v7891;
}
const BV v7892=x_c; (void)v7892;
const BV v7893=x_c; (void)v7893;
const BV v7894=x_variants; (void)v7894;
const BV v7895=x_variant; (void)v7895;
const BV v7896=f_findItem(v7893, v7894, v7895); (void)v7896;
const BV v7897=b_num("2"); (void)v7897;
const BV v7898=f_child(v7892, v7896, v7897); (void)v7898;
BV x_payload=v7898; (void)x_payload;
const BV v7899=x_c; (void)v7899;
const BV v7900=x_bindings; (void)v7900;
const BV v7901=x_i; (void)v7901;
const BV v7902=f_child(v7899, v7900, v7901); (void)v7902;
BV x_names=v7902; (void)x_names;
const BV v7904=b_num("0"); (void)v7904;
const BV v7905=x_c; (void)v7905;
const BV v7906=x_names; (void)v7906;
const BV v7907=f_arity(v7905, v7906); (void)v7907;
for(int v7903=v7904.i;v7903<v7907.i;v7903++){
BV x_j=bi(v7903); (void)x_j;
const BV v7908=x_c; (void)v7908;
const BV v7909=x_names; (void)v7909;
const BV v7910=x_j; (void)v7910;
const BV v7911=f_atom(v7908, v7909, v7910); (void)v7911;
BV x_key=v7911; (void)x_key;
const BV v7912=x_key; (void)v7912;
const BV v7913=bt("_"); (void)v7913;
const BV v7914=bb(b_cmp(v7912,v7913)!=0); (void)v7914;
if(v7914.i){
const BV v7915=x_inner; (void)v7915;
const BV v7916=x_key; (void)v7916;
const BV v7917=f_lookup(v7915, v7916); (void)v7917;
const BV v7918=bt(""); (void)v7918;
const BV v7919=bb(b_cmp(v7917,v7918)!=0); (void)v7919;
if(v7919.i){
const BV v7920=x_c; (void)v7920;
const BV v7921=bt("duplicate binding "); (void)v7921;
const BV v7922=x_key; (void)v7922;
const BV v7923=b_concat(v7921,v7922); (void)v7923;
const BV v7924=f_reject(v7920, v7923); (void)v7924;
return v7924;
}
const BV v7925=x_inner; (void)v7925;
const BV v7926=x_key; (void)v7926;
const BV v7927=x_c; (void)v7927;
const BV v7928=x_payload; (void)v7928;
const BV v7929=x_j; (void)v7929;
const BV v7930=f_typeAt(v7927, v7928, v7929); (void)v7930;
const BV v7931=x_mapping; (void)v7931;
const BV v7932=f_subst(v7930, v7931); (void)v7932;
const BV v7933=bb(0); (void)v7933;
const BV v7934=f_bind(v7925, v7926, v7932, v7933); (void)v7934;
}
}
}
const BV v7935=x_expr; (void)v7935;
if(v7935.i){
const BV v7936=x_inner; (void)v7936;
const BV v7937=x_body; (void)v7937;
const BV v7938=bt(""); (void)v7938;
const BV v7939=f_inferNode(v7936, v7937, v7938); (void)v7939;
BV x_actual=v7939; (void)x_actual;
const BV v7940=x_result; (void)v7940;
const BV v7941=bt(""); (void)v7941;
const BV v7942=bb(b_cmp(v7940,v7941)==0); (void)v7942;
if(v7942.i){
const BV v7943=x_actual; (void)v7943;
x_result=v7943;
}else{
const BV v7944=x_c; (void)v7944;
const BV v7945=x_result; (void)v7945;
const BV v7946=x_actual; (void)v7946;
const BV v7947=f_requireType(v7944, v7945, v7946); (void)v7947;
}
}else{
const BV v7948=x_inner; (void)v7948;
const BV v7949=x_body; (void)v7949;
const BV v7950=f_checkBlock(v7948, v7949); (void)v7950;
}
const BV v7951=x_c; (void)v7951;
const BV v7952=x_start; (void)v7952;
const BV v7953=f_parkMoves(v7951, v7952); (void)v7953;
}
const BV v7954=x_c; (void)v7954;
const BV v7955=x_start; (void)v7955;
const BV v7956=f_joinMoves(v7954, v7955); (void)v7956;
const BV v7957=x_result; (void)v7957;
const BV v7958=bt(""); (void)v7958;
const BV v7959=bb(b_cmp(v7957,v7958)==0); (void)v7959;
if(v7959.i){
const BV v7960=bt("Unit"); (void)v7960;
return v7960;
}
const BV v7961=x_result; (void)v7961;
return v7961;
return bi(0);}
BV f_captures(BV x_c, BV x_n, BV x_prefix, BV x_collect){
(void)x_c;
(void)x_n;
(void)x_prefix;
(void)x_collect;
const BV v7962=x_c; (void)v7962;
const BV v7963=b_field(v7962,0); (void)v7963;
const BV v7964=x_n; (void)v7964;
const BV v7965=b_at(v7963,v7964); (void)v7965;
const BV v7966=bt("("); (void)v7966;
const BV v7967=bb(b_cmp(v7965,v7966)!=0); (void)v7967;
if(v7967.i){
return bi(0);
}
const BV v7968=x_c; (void)v7968;
const BV v7969=x_n; (void)v7969;
const BV v7970=f_tag(v7968, v7969); (void)v7970;
BV x_kind=v7970; (void)x_kind;
const BV v7971=x_c; (void)v7971;
const BV v7972=x_n; (void)v7972;
const BV v7973=b_num("1"); (void)v7973;
const BV v7974=f_atom(v7971, v7972, v7973); (void)v7974;
BV x_name=v7974; (void)x_name;
const BV v7975=x_collect; (void)v7975;
if(v7975.i){
const BV v7976=x_kind; (void)v7976;
const BV v7977=bt("LetStmt"); (void)v7977;
const BV v7978=bb(b_cmp(v7976,v7977)==0); (void)v7978;
BV v7979=v7978;
if(!v7978.i){
const BV v7980=x_kind; (void)v7980;
const BV v7981=bt("ForStmt"); (void)v7981;
const BV v7982=bb(b_cmp(v7980,v7981)==0); (void)v7982;
v7979=v7982;}
const BV v7983=v7979; (void)v7983;
BV v7984=v7983;
if(!v7983.i){
const BV v7985=x_kind; (void)v7985;
const BV v7986=bt("SelectCase"); (void)v7986;
const BV v7987=bb(b_cmp(v7985,v7986)==0); (void)v7987;
v7984=v7987;}
const BV v7988=v7984; (void)v7988;
if(v7988.i){
const BV v7989=x_c; (void)v7989;
const BV v7990=x_prefix; (void)v7990;
const BV v7991=x_name; (void)v7991;
const BV v7992=b_concat(v7990,v7991); (void)v7992;
const BV v7993=b_num("1"); (void)v7993;
const BV v7994=f_mark(v7989, v7992, v7993); (void)v7994;
}
const BV v7995=x_kind; (void)v7995;
const BV v7996=bt("MatchStmt"); (void)v7996;
const BV v7997=bb(b_cmp(v7995,v7996)==0); (void)v7997;
BV v7998=v7997;
if(!v7997.i){
const BV v7999=x_kind; (void)v7999;
const BV v8000=bt("MatchExpr"); (void)v8000;
const BV v8001=bb(b_cmp(v7999,v8000)==0); (void)v8001;
v7998=v8001;}
const BV v8002=v7998; (void)v8002;
if(v8002.i){
const BV v8003=x_c; (void)v8003;
const BV v8004=x_c; (void)v8004;
const BV v8005=x_n; (void)v8005;
const BV v8006=b_num("3"); (void)v8006;
const BV v8007=f_child(v8004, v8005, v8006); (void)v8007;
const BV v8008=b_num("0"); (void)v8008;
const BV v8009=f_child(v8003, v8007, v8008); (void)v8009;
BV x_names=v8009; (void)x_names;
for(;;){
const BV v8010=x_names; (void)v8010;
const BV v8011=b_num("0"); (void)v8011;
const BV v8012=bb(b_cmp(v8010,v8011)!=0); (void)v8012;
if(!v8012.i)break;
const BV v8014=b_num("0"); (void)v8014;
const BV v8015=x_c; (void)v8015;
const BV v8016=x_names; (void)v8016;
const BV v8017=f_arity(v8015, v8016); (void)v8017;
for(int v8013=v8014.i;v8013<v8017.i;v8013++){
BV x_i=bi(v8013); (void)x_i;
const BV v8018=x_c; (void)v8018;
const BV v8019=x_prefix; (void)v8019;
const BV v8020=x_c; (void)v8020;
const BV v8021=x_names; (void)v8021;
const BV v8022=x_i; (void)v8022;
const BV v8023=f_atom(v8020, v8021, v8022); (void)v8023;
const BV v8024=b_concat(v8019,v8023); (void)v8024;
const BV v8025=b_num("1"); (void)v8025;
const BV v8026=f_mark(v8018, v8024, v8025); (void)v8026;
}
const BV v8027=x_c; (void)v8027;
const BV v8028=x_names; (void)v8028;
const BV v8029=f_sibling(v8027, v8028); (void)v8029;
x_names=v8029;
}
}
}else{
const BV v8030=x_kind; (void)v8030;
const BV v8031=bt("NameExpr"); (void)v8031;
const BV v8032=bb(b_cmp(v8030,v8031)==0); (void)v8032;
BV v8033=v8032;
if(!v8032.i){
const BV v8034=x_kind; (void)v8034;
const BV v8035=bt("AssignStmt"); (void)v8035;
const BV v8036=bb(b_cmp(v8034,v8035)==0); (void)v8036;
v8033=v8036;}
const BV v8037=v8033; (void)v8037;
if(v8037.i){
const BV v8038=x_c; (void)v8038;
const BV v8039=x_name; (void)v8039;
const BV v8040=f_lookup(v8038, v8039); (void)v8040;
BV x_key=v8040; (void)x_key;
const BV v8041=x_c; (void)v8041;
const BV v8042=x_prefix; (void)v8042;
const BV v8043=x_name; (void)v8043;
const BV v8044=b_concat(v8042,v8043); (void)v8044;
const BV v8045=f_number(v8041, v8044); (void)v8045;
const BV v8046=b_num("0"); (void)v8046;
const BV v8047=bb(b_cmp(v8045,v8046)==0); (void)v8047;
BV v8048=v8047;
if(v8047.i){
const BV v8049=x_c; (void)v8049;
const BV v8050=bt("var"); (void)v8050;
const BV v8051=x_key; (void)v8051;
const BV v8052=b_concat(v8050,v8051); (void)v8052;
const BV v8053=f_number(v8049, v8052); (void)v8053;
const BV v8054=b_num("0"); (void)v8054;
const BV v8055=bb(b_cmp(v8053,v8054)!=0); (void)v8055;
v8048=v8055;}
const BV v8056=v8048; (void)v8056;
if(v8056.i){
const BV v8057=x_c; (void)v8057;
const BV v8058=x_key; (void)v8058;
const BV v8059=f_fact(v8057, v8058); (void)v8059;
const BV v8060=f_baseType(v8059); (void)v8060;
BV x_base=v8060; (void)x_base;
const BV v8061=x_base; (void)v8061;
const BV v8062=bt("Channel"); (void)v8062;
const BV v8063=bb(b_cmp(v8061,v8062)!=0); (void)v8063;
BV v8064=v8063;
if(v8063.i){
const BV v8065=x_base; (void)v8065;
const BV v8066=bt("Mutex"); (void)v8066;
const BV v8067=bb(b_cmp(v8065,v8066)!=0); (void)v8067;
v8064=v8067;}
const BV v8068=v8064; (void)v8068;
BV v8069=v8068;
if(v8068.i){
const BV v8070=x_base; (void)v8070;
const BV v8071=bt("Atomic"); (void)v8071;
const BV v8072=bb(b_cmp(v8070,v8071)!=0); (void)v8072;
v8069=v8072;}
const BV v8073=v8069; (void)v8073;
BV v8074=v8073;
if(v8073.i){
const BV v8075=x_base; (void)v8075;
const BV v8076=bt("CancelToken"); (void)v8076;
const BV v8077=bb(b_cmp(v8075,v8076)!=0); (void)v8077;
v8074=v8077;}
const BV v8078=v8074; (void)v8078;
if(v8078.i){
const BV v8079=x_c; (void)v8079;
const BV v8080=x_prefix; (void)v8080;
const BV v8081=f_fact(v8079, v8080); (void)v8081;
BV x_prior=v8081; (void)x_prior;
const BV v8082=x_prior; (void)v8082;
const BV v8083=bt(""); (void)v8083;
const BV v8084=bb(b_cmp(v8082,v8083)==0); (void)v8084;
BV v8085=v8084;
if(!v8084.i){
const BV v8086=x_name; (void)v8086;
const BV v8087=x_prior; (void)v8087;
const BV v8088=f_precedes(v8086, v8087); (void)v8088;
v8085=v8088;}
const BV v8089=v8085; (void)v8089;
if(v8089.i){
const BV v8090=x_c; (void)v8090;
const BV v8091=x_prefix; (void)v8091;
const BV v8092=x_name; (void)v8092;
const BV v8093=f_save(v8090, v8091, v8092); (void)v8093;
}
}
}
}
}
const BV v8094=x_c; (void)v8094;
const BV v8095=x_n; (void)v8095;
const BV v8096=b_num("0"); (void)v8096;
const BV v8097=f_child(v8094, v8095, v8096); (void)v8097;
BV x_k=v8097; (void)x_k;
for(;;){
const BV v8098=x_k; (void)v8098;
const BV v8099=b_num("0"); (void)v8099;
const BV v8100=bb(b_cmp(v8098,v8099)!=0); (void)v8100;
if(!v8100.i)break;
const BV v8101=x_c; (void)v8101;
const BV v8102=x_k; (void)v8102;
const BV v8103=x_prefix; (void)v8103;
const BV v8104=x_collect; (void)v8104;
const BV v8105=f_captures(v8101, v8102, v8103, v8104); (void)v8105;
const BV v8106=x_c; (void)v8106;
const BV v8107=x_k; (void)v8107;
const BV v8108=f_sibling(v8106, v8107); (void)v8108;
x_k=v8108;
}
return bi(0);}
BV f_assignPart(BV x_c, BV x_target, BV x_value, BV x_field){
(void)x_c;
(void)x_target;
(void)x_value;
(void)x_field;
const BV v8109=x_c; (void)v8109;
const BV v8110=x_target; (void)v8110;
const BV v8111=b_num("1"); (void)v8111;
const BV v8112=f_child(v8109, v8110, v8111); (void)v8112;
BV x_obj=v8112; (void)x_obj;
const BV v8113=x_c; (void)v8113;
const BV v8114=x_obj; (void)v8114;
const BV v8115=bt(""); (void)v8115;
const BV v8116=f_inferNode(v8113, v8114, v8115); (void)v8116;
BV x_ty=v8116; (void)x_ty;
const BV v8117=x_ty; (void)v8117;
const BV v8118=f_baseType(v8117); (void)v8118;
BV x_base=v8118; (void)x_base;
const BV v8119=x_field; (void)v8119;
const BV v8120=bb(!v8119.i); (void)v8120;
BV v8121=v8120;
if(v8120.i){
const BV v8122=x_ty; (void)v8122;
const BV v8123=bt("PyValue"); (void)v8123;
const BV v8124=bb(b_cmp(v8122,v8123)==0); (void)v8124;
v8121=v8124;}
const BV v8125=v8121; (void)v8125;
if(v8125.i){
const BV v8126=x_c; (void)v8126;
const BV v8127=x_target; (void)v8127;
const BV v8128=f_indexType(v8126, v8127); (void)v8128;
const BV v8129=x_c; (void)v8129;
const BV v8130=x_value; (void)v8130;
const BV v8131=bt(""); (void)v8131;
const BV v8132=f_inferNode(v8129, v8130, v8131); (void)v8132;
BV x_actual=v8132; (void)x_actual;
const BV v8133=x_actual; (void)v8133;
const BV v8134=f_marshalable(v8133); (void)v8134;
const BV v8135=bb(!v8134.i); (void)v8135;
if(v8135.i){
const BV v8136=x_c; (void)v8136;
const BV v8137=bt("cannot marshal "); (void)v8137;
const BV v8138=x_actual; (void)v8138;
const BV v8139=b_concat(v8137,v8138); (void)v8139;
const BV v8140=bt(" to PyValue"); (void)v8140;
const BV v8141=b_concat(v8139,v8140); (void)v8141;
const BV v8142=f_reject(v8136, v8141); (void)v8142;
}
return bi(0);
}
const BV v8143=x_base; (void)v8143;
const BV v8144=bt("Ref"); (void)v8144;
const BV v8145=bb(b_cmp(v8143,v8144)==0); (void)v8145;
if(v8145.i){
const BV v8146=x_c; (void)v8146;
const BV v8147=bt("cannot assign through immutable reference"); (void)v8147;
const BV v8148=f_reject(v8146, v8147); (void)v8148;
}
const BV v8149=x_c; (void)v8149;
const BV v8150=x_obj; (void)v8150;
const BV v8151=f_tag(v8149, v8150); (void)v8151;
const BV v8152=bt("DerefExpr"); (void)v8152;
const BV v8153=bb(b_cmp(v8151,v8152)==0); (void)v8153;
BV v8154=v8153;
if(v8153.i){
const BV v8155=x_field; (void)v8155;
BV v8156=v8155;
if(!v8155.i){
const BV v8157=x_base; (void)v8157;
const BV v8158=bt("Array"); (void)v8158;
const BV v8159=bb(b_cmp(v8157,v8158)==0); (void)v8159;
v8156=v8159;}
const BV v8160=v8156; (void)v8160;
v8154=v8160;}
const BV v8161=v8154; (void)v8161;
if(v8161.i){
const BV v8162=x_c; (void)v8162;
const BV v8163=x_c; (void)v8163;
const BV v8164=x_obj; (void)v8164;
const BV v8165=b_num("1"); (void)v8165;
const BV v8166=f_child(v8163, v8164, v8165); (void)v8166;
const BV v8167=bt(""); (void)v8167;
const BV v8168=f_inferNode(v8162, v8166, v8167); (void)v8168;
const BV v8169=f_baseType(v8168); (void)v8169;
BV x_refTy=v8169; (void)x_refTy;
const BV v8170=x_refTy; (void)v8170;
const BV v8171=bt("Ref"); (void)v8171;
const BV v8172=bb(b_cmp(v8170,v8171)==0); (void)v8172;
BV v8173=v8172;
if(!v8172.i){
const BV v8174=x_field; (void)v8174;
const BV v8175=bb(!v8174.i); (void)v8175;
BV v8176=v8175;
if(v8175.i){
const BV v8177=x_refTy; (void)v8177;
const BV v8178=bt("MutRef"); (void)v8178;
const BV v8179=bb(b_cmp(v8177,v8178)!=0); (void)v8179;
v8176=v8179;}
const BV v8180=v8176; (void)v8180;
v8173=v8180;}
const BV v8181=v8173; (void)v8181;
if(v8181.i){
const BV v8182=x_c; (void)v8182;
const BV v8183=bt("cannot assign through immutable reference"); (void)v8183;
const BV v8184=f_reject(v8182, v8183); (void)v8184;
}
const BV v8185=x_refTy; (void)v8185;
const BV v8186=bt("MutRef"); (void)v8186;
const BV v8187=bb(b_cmp(v8185,v8186)!=0); (void)v8187;
if(v8187.i){
const BV v8188=x_c; (void)v8188;
const BV v8189=bt("field assignment target must be a mutable reference"); (void)v8189;
const BV v8190=f_reject(v8188, v8189); (void)v8190;
}
}else{
const BV v8191=x_base; (void)v8191;
const BV v8192=bt("MutRef"); (void)v8192;
const BV v8193=bb(b_cmp(v8191,v8192)!=0); (void)v8193;
if(v8193.i){
const BV v8194=x_c; (void)v8194;
const BV v8195=x_obj; (void)v8195;
const BV v8196=b_num("1"); (void)v8196;
const BV v8197=f_atom(v8194, v8195, v8196); (void)v8197;
BV x_name=v8197; (void)x_name;
const BV v8198=x_c; (void)v8198;
const BV v8199=x_obj; (void)v8199;
const BV v8200=f_tag(v8198, v8199); (void)v8200;
const BV v8201=bt("NameExpr"); (void)v8201;
const BV v8202=bb(b_cmp(v8200,v8201)!=0); (void)v8202;
if(v8202.i){
const BV v8203=x_field; (void)v8203;
if(v8203.i){
const BV v8204=x_c; (void)v8204;
const BV v8205=bt("field assignment target must be a record binding"); (void)v8205;
const BV v8206=f_reject(v8204, v8205); (void)v8206;
}else{
const BV v8207=x_c; (void)v8207;
const BV v8208=bt("index assignment target must be an array or map binding"); (void)v8208;
const BV v8209=f_reject(v8207, v8208); (void)v8209;
}
}
const BV v8210=x_c; (void)v8210;
const BV v8211=bt("var"); (void)v8211;
const BV v8212=x_c; (void)v8212;
const BV v8213=x_name; (void)v8213;
const BV v8214=f_lookup(v8212, v8213); (void)v8214;
const BV v8215=b_concat(v8211,v8214); (void)v8215;
const BV v8216=f_number(v8210, v8215); (void)v8216;
const BV v8217=b_num("0"); (void)v8217;
const BV v8218=bb(b_cmp(v8216,v8217)==0); (void)v8218;
if(v8218.i){
const BV v8219=x_field; (void)v8219;
if(v8219.i){
const BV v8220=x_c; (void)v8220;
const BV v8221=bt("cannot assign to field of immutable binding "); (void)v8221;
const BV v8222=x_name; (void)v8222;
const BV v8223=b_concat(v8221,v8222); (void)v8223;
const BV v8224=f_reject(v8220, v8223); (void)v8224;
}else{
const BV v8225=x_c; (void)v8225;
const BV v8226=bt("cannot assign through immutable binding "); (void)v8226;
const BV v8227=x_name; (void)v8227;
const BV v8228=b_concat(v8226,v8227); (void)v8228;
const BV v8229=f_reject(v8225, v8228); (void)v8229;
}
}
}
}
const BV v8230=x_c; (void)v8230;
const BV v8231=x_c; (void)v8231;
const BV v8232=x_target; (void)v8232;
const BV v8233=bt(""); (void)v8233;
const BV v8234=f_inferNode(v8231, v8232, v8233); (void)v8234;
const BV v8235=x_c; (void)v8235;
const BV v8236=x_value; (void)v8236;
const BV v8237=bt(""); (void)v8237;
const BV v8238=f_inferNode(v8235, v8236, v8237); (void)v8238;
const BV v8239=f_requireType(v8230, v8234, v8238); (void)v8239;
return bi(0);}
BV f_checkSelect(BV x_c, BV x_cases, BV x_fallback){
(void)x_c;
(void)x_cases;
(void)x_fallback;
const BV v8240=x_c; (void)v8240;
const BV v8241=bt("concurrency"); (void)v8241;
const BV v8242=f_requireEffect(v8240, v8241); (void)v8242;
const BV v8243=x_c; (void)v8243;
const BV v8244=x_cases; (void)v8244;
const BV v8245=b_num("0"); (void)v8245;
const BV v8246=f_child(v8243, v8244, v8245); (void)v8246;
BV x_arm=v8246; (void)x_arm;
const BV v8247=x_c; (void)v8247;
const BV v8248=f_snapshotMoves(v8247); (void)v8248;
BV x_start=v8248; (void)x_start;
for(;;){
const BV v8249=x_arm; (void)v8249;
const BV v8250=b_num("0"); (void)v8250;
const BV v8251=bb(b_cmp(v8249,v8250)!=0); (void)v8251;
if(!v8251.i)break;
const BV v8252=x_c; (void)v8252;
const BV v8253=x_arm; (void)v8253;
const BV v8254=b_num("2"); (void)v8254;
const BV v8255=f_child(v8252, v8253, v8254); (void)v8255;
BV x_op=v8255; (void)x_op;
const BV v8256=x_c; (void)v8256;
const BV v8257=x_op; (void)v8257;
const BV v8258=b_num("1"); (void)v8258;
const BV v8259=f_child(v8256, v8257, v8258); (void)v8259;
BV x_callee=v8259; (void)x_callee;
const BV v8260=x_c; (void)v8260;
const BV v8261=x_op; (void)v8261;
const BV v8262=b_num("2"); (void)v8262;
const BV v8263=f_child(v8260, v8261, v8262); (void)v8263;
BV x_args=v8263; (void)x_args;
const BV v8264=x_c; (void)v8264;
const BV v8265=x_op; (void)v8265;
const BV v8266=f_tag(v8264, v8265); (void)v8266;
const BV v8267=bt("CallExpr"); (void)v8267;
const BV v8268=bb(b_cmp(v8266,v8267)!=0); (void)v8268;
BV v8269=v8268;
if(!v8268.i){
const BV v8270=x_c; (void)v8270;
const BV v8271=x_callee; (void)v8271;
const BV v8272=f_tag(v8270, v8271); (void)v8272;
const BV v8273=bt("NameExpr"); (void)v8273;
const BV v8274=bb(b_cmp(v8272,v8273)!=0); (void)v8274;
v8269=v8274;}
const BV v8275=v8269; (void)v8275;
if(v8275.i){
const BV v8276=x_c; (void)v8276;
const BV v8277=bt("select case must receive with recv(channel)"); (void)v8277;
const BV v8278=f_reject(v8276, v8277); (void)v8278;
return bi(0);
}
const BV v8279=x_c; (void)v8279;
const BV v8280=x_callee; (void)v8280;
const BV v8281=b_num("1"); (void)v8281;
const BV v8282=f_atom(v8279, v8280, v8281); (void)v8282;
const BV v8283=bt("recv"); (void)v8283;
const BV v8284=bb(b_cmp(v8282,v8283)!=0); (void)v8284;
BV v8285=v8284;
if(!v8284.i){
const BV v8286=x_c; (void)v8286;
const BV v8287=x_args; (void)v8287;
const BV v8288=f_arity(v8286, v8287); (void)v8288;
const BV v8289=b_num("1"); (void)v8289;
const BV v8290=bb(b_cmp(v8288,v8289)!=0); (void)v8290;
v8285=v8290;}
const BV v8291=v8285; (void)v8291;
if(v8291.i){
const BV v8292=x_c; (void)v8292;
const BV v8293=bt("select case must use recv(channel)"); (void)v8293;
const BV v8294=f_reject(v8292, v8293); (void)v8294;
return bi(0);
}
const BV v8295=x_c; (void)v8295;
const BV v8296=x_c; (void)v8296;
const BV v8297=x_args; (void)v8297;
const BV v8298=b_num("0"); (void)v8298;
const BV v8299=f_child(v8296, v8297, v8298); (void)v8299;
const BV v8300=bt(""); (void)v8300;
const BV v8301=f_inferNode(v8295, v8299, v8300); (void)v8301;
BV x_ty=v8301; (void)x_ty;
const BV v8302=x_ty; (void)v8302;
const BV v8303=f_baseType(v8302); (void)v8303;
const BV v8304=bt("Channel"); (void)v8304;
const BV v8305=bb(b_cmp(v8303,v8304)!=0); (void)v8305;
BV v8306=v8305;
if(!v8305.i){
const BV v8307=x_ty; (void)v8307;
const BV v8308=f_typeCount(v8307); (void)v8308;
const BV v8309=b_num("1"); (void)v8309;
const BV v8310=bb(b_cmp(v8308,v8309)!=0); (void)v8310;
v8306=v8310;}
const BV v8311=v8306; (void)v8311;
if(v8311.i){
const BV v8312=x_c; (void)v8312;
const BV v8313=bt("select case recv expects Channel<T>"); (void)v8313;
const BV v8314=f_reject(v8312, v8313); (void)v8314;
return bi(0);
}
const BV v8315=x_c; (void)v8315;
const BV v8316=x_arm; (void)v8316;
const BV v8317=f_enter(v8315, v8316); (void)v8317;
BV x_inner=v8317; (void)x_inner;
const BV v8318=x_c; (void)v8318;
const BV v8319=x_arm; (void)v8319;
const BV v8320=b_num("1"); (void)v8320;
const BV v8321=f_atom(v8318, v8319, v8320); (void)v8321;
BV x_name=v8321; (void)x_name;
const BV v8322=x_name; (void)v8322;
const BV v8323=bt("~"); (void)v8323;
const BV v8324=bb(b_cmp(v8322,v8323)!=0); (void)v8324;
if(v8324.i){
const BV v8325=x_inner; (void)v8325;
const BV v8326=x_name; (void)v8326;
const BV v8327=x_ty; (void)v8327;
const BV v8328=b_num("0"); (void)v8328;
const BV v8329=f_typeArg(v8327, v8328); (void)v8329;
const BV v8330=bb(0); (void)v8330;
const BV v8331=f_bind(v8325, v8326, v8329, v8330); (void)v8331;
}
const BV v8332=x_inner; (void)v8332;
const BV v8333=x_c; (void)v8333;
const BV v8334=x_arm; (void)v8334;
const BV v8335=b_num("3"); (void)v8335;
const BV v8336=f_child(v8333, v8334, v8335); (void)v8336;
const BV v8337=f_checkBlock(v8332, v8336); (void)v8337;
const BV v8338=x_c; (void)v8338;
const BV v8339=x_start; (void)v8339;
const BV v8340=f_parkMoves(v8338, v8339); (void)v8340;
const BV v8341=x_c; (void)v8341;
const BV v8342=x_arm; (void)v8342;
const BV v8343=f_sibling(v8341, v8342); (void)v8343;
x_arm=v8343;
}
const BV v8344=x_c; (void)v8344;
const BV v8345=x_fallback; (void)v8345;
const BV v8346=f_tag(v8344, v8345); (void)v8346;
const BV v8347=bt("Block"); (void)v8347;
const BV v8348=bb(b_cmp(v8346,v8347)==0); (void)v8348;
if(v8348.i){
const BV v8349=x_c; (void)v8349;
const BV v8350=x_fallback; (void)v8350;
const BV v8351=f_enter(v8349, v8350); (void)v8351;
const BV v8352=x_fallback; (void)v8352;
const BV v8353=f_checkBlock(v8351, v8352); (void)v8353;
const BV v8354=x_c; (void)v8354;
const BV v8355=x_start; (void)v8355;
const BV v8356=f_parkMoves(v8354, v8355); (void)v8356;
}
const BV v8357=x_c; (void)v8357;
const BV v8358=x_start; (void)v8358;
const BV v8359=f_joinMoves(v8357, v8358); (void)v8359;
return bi(0);}
BV f_checkParallelBody(BV x_c, BV x_n, BV x_nested){
(void)x_c;
(void)x_n;
(void)x_nested;
const BV v8360=x_c; (void)v8360;
const BV v8361=x_n; (void)v8361;
const BV v8362=f_tag(v8360, v8361); (void)v8362;
BV x_kind=v8362; (void)x_kind;
const BV v8363=x_kind; (void)v8363;
const BV v8364=bt("ReturnStmt"); (void)v8364;
const BV v8365=bb(b_cmp(v8363,v8364)==0); (void)v8365;
BV v8366=v8365;
if(!v8365.i){
const BV v8367=x_kind; (void)v8367;
const BV v8368=bt("TryExpr"); (void)v8368;
const BV v8369=bb(b_cmp(v8367,v8368)==0); (void)v8369;
v8366=v8369;}
const BV v8370=v8366; (void)v8370;
if(v8370.i){
const BV v8371=x_c; (void)v8371;
const BV v8372=bt("parallel for cannot return or propagate errors"); (void)v8372;
const BV v8373=f_reject(v8371, v8372); (void)v8373;
}
const BV v8374=x_nested; (void)v8374;
const BV v8375=bb(!v8374.i); (void)v8375;
BV v8376=v8375;
if(v8375.i){
const BV v8377=x_kind; (void)v8377;
const BV v8378=bt("BreakStmt"); (void)v8378;
const BV v8379=bb(b_cmp(v8377,v8378)==0); (void)v8379;
BV v8380=v8379;
if(!v8379.i){
const BV v8381=x_kind; (void)v8381;
const BV v8382=bt("ContinueStmt"); (void)v8382;
const BV v8383=bb(b_cmp(v8381,v8382)==0); (void)v8383;
v8380=v8383;}
const BV v8384=v8380; (void)v8384;
v8376=v8384;}
const BV v8385=v8376; (void)v8385;
if(v8385.i){
const BV v8386=x_c; (void)v8386;
const BV v8387=bt("parallel for cannot break or continue"); (void)v8387;
const BV v8388=f_reject(v8386, v8387); (void)v8388;
}
const BV v8389=x_nested; (void)v8389;
BV v8390=v8389;
if(!v8389.i){
const BV v8391=x_kind; (void)v8391;
const BV v8392=bt("ForStmt"); (void)v8392;
const BV v8393=bb(b_cmp(v8391,v8392)==0); (void)v8393;
v8390=v8393;}
const BV v8394=v8390; (void)v8394;
BV v8395=v8394;
if(!v8394.i){
const BV v8396=x_kind; (void)v8396;
const BV v8397=bt("WhileStmt"); (void)v8397;
const BV v8398=bb(b_cmp(v8396,v8397)==0); (void)v8398;
v8395=v8398;}
const BV v8399=v8395; (void)v8399;
BV v8400=v8399;
if(!v8399.i){
const BV v8401=x_kind; (void)v8401;
const BV v8402=bt("DoWhileStmt"); (void)v8402;
const BV v8403=bb(b_cmp(v8401,v8402)==0); (void)v8403;
v8400=v8403;}
const BV v8404=v8400; (void)v8404;
BV x_inside=v8404; (void)x_inside;
const BV v8405=x_c; (void)v8405;
const BV v8406=x_n; (void)v8406;
const BV v8407=b_num("0"); (void)v8407;
const BV v8408=f_child(v8405, v8406, v8407); (void)v8408;
BV x_k=v8408; (void)x_k;
for(;;){
const BV v8409=x_k; (void)v8409;
const BV v8410=b_num("0"); (void)v8410;
const BV v8411=bb(b_cmp(v8409,v8410)!=0); (void)v8411;
if(!v8411.i)break;
const BV v8412=x_c; (void)v8412;
const BV v8413=x_k; (void)v8413;
const BV v8414=x_inside; (void)v8414;
const BV v8415=f_checkParallelBody(v8412, v8413, v8414); (void)v8415;
const BV v8416=x_c; (void)v8416;
const BV v8417=x_k; (void)v8417;
const BV v8418=f_sibling(v8416, v8417); (void)v8418;
x_k=v8418;
}
return bi(0);}
BV f_checkStatement(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v8419=x_c; (void)v8419;
const BV v8420=x_n; (void)v8420;
const BV v8421=f_tag(v8419, v8420); (void)v8421;
BV x_kind=v8421; (void)x_kind;
const BV v8422=x_c; (void)v8422;
const BV v8423=x_n; (void)v8423;
const BV v8424=b_num("1"); (void)v8424;
const BV v8425=f_child(v8422, v8423, v8424); (void)v8425;
BV x_a=v8425; (void)x_a;
const BV v8426=x_c; (void)v8426;
const BV v8427=x_n; (void)v8427;
const BV v8428=b_num("2"); (void)v8428;
const BV v8429=f_child(v8426, v8427, v8428); (void)v8429;
BV x_b=v8429; (void)x_b;
const BV v8430=x_c; (void)v8430;
const BV v8431=x_n; (void)v8431;
const BV v8432=b_num("3"); (void)v8432;
const BV v8433=f_child(v8430, v8431, v8432); (void)v8433;
BV x_d=v8433; (void)x_d;
const BV v8434=x_c; (void)v8434;
const BV v8435=b_field(v8434,0); (void)v8435;
const BV v8436=x_a; (void)v8436;
const BV v8437=b_at(v8435,v8436); (void)v8437;
BV x_name=v8437; (void)x_name;
const BV v8438=x_kind; (void)v8438;
const BV v8439=bt("ParallelForStmt"); (void)v8439;
const BV v8440=bb(b_cmp(v8438,v8439)==0); (void)v8440;
if(v8440.i){
const BV v8441=x_c; (void)v8441;
const BV v8442=bt("concurrency"); (void)v8442;
const BV v8443=f_requireEffect(v8441, v8442); (void)v8443;
const BV v8444=x_name; (void)v8444;
const BV v8445=bt("~"); (void)v8445;
const BV v8446=bb(b_cmp(v8444,v8445)!=0); (void)v8446;
if(v8446.i){
const BV v8447=b_num("0"); (void)v8447;
BV x_workers=v8447; (void)x_workers;
const BV v8449=b_num("0"); (void)v8449;
const BV v8450=x_name; (void)v8450;
const BV v8451=b_text_len(v8450); (void)v8451;
for(int v8448=v8449.i;v8448<v8451.i;v8448++){
BV x_i=bi(v8448); (void)x_i;
const BV v8452=x_workers; (void)v8452;
const BV v8453=b_num("32"); (void)v8453;
const BV v8454=bb(b_cmp(v8452,v8453)<=0); (void)v8454;
if(v8454.i){
const BV v8455=x_workers; (void)v8455;
const BV v8456=b_num("10"); (void)v8456;
const BV v8457=bi((int32_t)((uint32_t)v8455.i*(uint32_t)v8456.i)); (void)v8457;
const BV v8458=x_name; (void)v8458;
const BV v8459=x_i; (void)v8459;
const BV v8460=b_text_byte_at(v8458, v8459); (void)v8460;
const BV v8461=b_num("48"); (void)v8461;
const BV v8462=bi((int32_t)((uint32_t)v8460.i-(uint32_t)v8461.i)); (void)v8462;
const BV v8463=bi((int32_t)((uint32_t)v8457.i+(uint32_t)v8462.i)); (void)v8463;
x_workers=v8463;
}
}
const BV v8464=x_workers; (void)v8464;
const BV v8465=b_num("1"); (void)v8465;
const BV v8466=bb(b_cmp(v8464,v8465)<0); (void)v8466;
BV v8467=v8466;
if(!v8466.i){
const BV v8468=x_workers; (void)v8468;
const BV v8469=b_num("32"); (void)v8469;
const BV v8470=bb(b_cmp(v8468,v8469)>0); (void)v8470;
v8467=v8470;}
const BV v8471=v8467; (void)v8471;
if(v8471.i){
const BV v8472=x_c; (void)v8472;
const BV v8473=bt("parallel for expects 1..32 workers"); (void)v8473;
const BV v8474=f_reject(v8472, v8473); (void)v8474;
}
}
const BV v8475=x_c; (void)v8475;
const BV v8476=x_c; (void)v8476;
const BV v8477=x_b; (void)v8477;
const BV v8478=b_num("2"); (void)v8478;
const BV v8479=f_child(v8476, v8477, v8478); (void)v8479;
const BV v8480=f_tag(v8475, v8479); (void)v8480;
const BV v8481=bt("RangeExpr"); (void)v8481;
const BV v8482=bb(b_cmp(v8480,v8481)!=0); (void)v8482;
if(v8482.i){
const BV v8483=x_c; (void)v8483;
const BV v8484=bt("parallel for requires an Int32 range"); (void)v8484;
const BV v8485=f_reject(v8483, v8484); (void)v8485;
}
const BV v8486=x_c; (void)v8486;
const BV v8487=x_b; (void)v8487;
const BV v8488=b_num("3"); (void)v8488;
const BV v8489=f_child(v8486, v8487, v8488); (void)v8489;
BV x_body=v8489; (void)x_body;
const BV v8490=x_c; (void)v8490;
const BV v8491=x_body; (void)v8491;
const BV v8492=bb(0); (void)v8492;
const BV v8493=f_checkParallelBody(v8490, v8491, v8492); (void)v8493;
const BV v8494=bt("local"); (void)v8494;
const BV v8495=x_n; (void)v8495;
const BV v8496=b_int_to_text(v8495); (void)v8496;
const BV v8497=b_concat(v8494,v8496); (void)v8497;
const BV v8498=bt(":"); (void)v8498;
const BV v8499=b_concat(v8497,v8498); (void)v8499;
BV x_prefix=v8499; (void)x_prefix;
const BV v8500=x_c; (void)v8500;
const BV v8501=x_prefix; (void)v8501;
const BV v8502=x_c; (void)v8502;
const BV v8503=x_b; (void)v8503;
const BV v8504=b_num("1"); (void)v8504;
const BV v8505=f_atom(v8502, v8503, v8504); (void)v8505;
const BV v8506=b_concat(v8501,v8505); (void)v8506;
const BV v8507=b_num("1"); (void)v8507;
const BV v8508=f_mark(v8500, v8506, v8507); (void)v8508;
const BV v8509=x_c; (void)v8509;
const BV v8510=x_body; (void)v8510;
const BV v8511=x_prefix; (void)v8511;
const BV v8512=bb(1); (void)v8512;
const BV v8513=f_captures(v8509, v8510, v8511, v8512); (void)v8513;
const BV v8514=x_c; (void)v8514;
const BV v8515=x_body; (void)v8515;
const BV v8516=x_prefix; (void)v8516;
const BV v8517=bb(0); (void)v8517;
const BV v8518=f_captures(v8514, v8515, v8516, v8517); (void)v8518;
const BV v8519=x_c; (void)v8519;
const BV v8520=x_prefix; (void)v8520;
const BV v8521=f_fact(v8519, v8520); (void)v8521;
BV x_blocked=v8521; (void)x_blocked;
const BV v8522=x_blocked; (void)v8522;
const BV v8523=bt(""); (void)v8523;
const BV v8524=bb(b_cmp(v8522,v8523)!=0); (void)v8524;
if(v8524.i){
const BV v8525=x_c; (void)v8525;
const BV v8526=bt("parallel for cannot capture mutable "); (void)v8526;
const BV v8527=x_blocked; (void)v8527;
const BV v8528=b_concat(v8526,v8527); (void)v8528;
const BV v8529=f_reject(v8525, v8528); (void)v8529;
}
const BV v8530=x_c; (void)v8530;
const BV v8531=x_b; (void)v8531;
const BV v8532=f_checkStatement(v8530, v8531); (void)v8532;
}else{
const BV v8533=x_kind; (void)v8533;
const BV v8534=bt("LetStmt"); (void)v8534;
const BV v8535=bb(b_cmp(v8533,v8534)==0); (void)v8535;
if(v8535.i){
const BV v8536=x_c; (void)v8536;
const BV v8537=x_n; (void)v8537;
const BV v8538=b_num("2"); (void)v8538;
const BV v8539=f_typeAt(v8536, v8537, v8538); (void)v8539;
BV x_ty=v8539; (void)x_ty;
const BV v8540=x_c; (void)v8540;
const BV v8541=x_d; (void)v8541;
const BV v8542=x_ty; (void)v8542;
const BV v8543=f_inferNode(v8540, v8541, v8542); (void)v8543;
BV x_actual=v8543; (void)x_actual;
const BV v8544=x_ty; (void)v8544;
const BV v8545=bt(""); (void)v8545;
const BV v8546=bb(b_cmp(v8544,v8545)==0); (void)v8546;
if(v8546.i){
const BV v8547=x_actual; (void)v8547;
x_ty=v8547;
}
const BV v8548=x_ty; (void)v8548;
const BV v8549=f_unsignedType(v8548); (void)v8549;
BV v8550=v8549;
if(v8549.i){
const BV v8551=x_actual; (void)v8551;
const BV v8552=bt("Int32"); (void)v8552;
const BV v8553=bb(b_cmp(v8551,v8552)==0); (void)v8553;
v8550=v8553;}
const BV v8554=v8550; (void)v8554;
if(v8554.i){
const BV v8555=x_c; (void)v8555;
const BV v8556=x_d; (void)v8556;
const BV v8557=f_tag(v8555, v8556); (void)v8557;
const BV v8558=bt("IntLiteral"); (void)v8558;
const BV v8559=bb(b_cmp(v8557,v8558)==0); (void)v8559;
BV v8560=v8559;
if(v8559.i){
const BV v8561=x_c; (void)v8561;
const BV v8562=x_d; (void)v8562;
const BV v8563=b_num("1"); (void)v8563;
const BV v8564=f_atom(v8561, v8562, v8563); (void)v8564;
const BV v8565=x_ty; (void)v8565;
const BV v8566=f_fitsUnsigned(v8564, v8565); (void)v8566;
const BV v8567=bb(!v8566.i); (void)v8567;
v8560=v8567;}
const BV v8568=v8560; (void)v8568;
if(v8568.i){
const BV v8569=x_c; (void)v8569;
const BV v8570=bt("integer literal out of range for "); (void)v8570;
const BV v8571=x_ty; (void)v8571;
const BV v8572=b_concat(v8570,v8571); (void)v8572;
const BV v8573=f_reject(v8569, v8572); (void)v8573;
}
const BV v8574=x_ty; (void)v8574;
x_actual=v8574;
}
const BV v8575=x_c; (void)v8575;
const BV v8576=x_ty; (void)v8576;
const BV v8577=x_actual; (void)v8577;
const BV v8578=f_requireType(v8575, v8576, v8577); (void)v8578;
const BV v8579=x_c; (void)v8579;
const BV v8580=x_name; (void)v8580;
const BV v8581=f_lookup(v8579, v8580); (void)v8581;
const BV v8582=bt(""); (void)v8582;
const BV v8583=bb(b_cmp(v8581,v8582)!=0); (void)v8583;
if(v8583.i){
const BV v8584=x_c; (void)v8584;
const BV v8585=bt("duplicate binding "); (void)v8585;
const BV v8586=x_name; (void)v8586;
const BV v8587=b_concat(v8585,v8586); (void)v8587;
const BV v8588=f_reject(v8584, v8587); (void)v8588;
}
const BV v8589=x_c; (void)v8589;
const BV v8590=x_name; (void)v8590;
const BV v8591=x_ty; (void)v8591;
const BV v8592=x_c; (void)v8592;
const BV v8593=x_n; (void)v8593;
const BV v8594=b_num("4"); (void)v8594;
const BV v8595=f_atom(v8592, v8593, v8594); (void)v8595;
const BV v8596=bt("true"); (void)v8596;
const BV v8597=bb(b_cmp(v8595,v8596)==0); (void)v8597;
const BV v8598=f_bind(v8589, v8590, v8591, v8597); (void)v8598;
}else{
const BV v8599=x_kind; (void)v8599;
const BV v8600=bt("AssignStmt"); (void)v8600;
const BV v8601=bb(b_cmp(v8599,v8600)==0); (void)v8601;
if(v8601.i){
const BV v8602=x_c; (void)v8602;
const BV v8603=x_name; (void)v8603;
const BV v8604=f_lookup(v8602, v8603); (void)v8604;
BV x_key=v8604; (void)x_key;
const BV v8605=x_key; (void)v8605;
const BV v8606=bt(""); (void)v8606;
const BV v8607=bb(b_cmp(v8605,v8606)==0); (void)v8607;
if(v8607.i){
const BV v8608=x_c; (void)v8608;
const BV v8609=bt("unknown binding "); (void)v8609;
const BV v8610=x_name; (void)v8610;
const BV v8611=b_concat(v8609,v8610); (void)v8611;
const BV v8612=f_reject(v8608, v8611); (void)v8612;
}
const BV v8613=x_c; (void)v8613;
const BV v8614=bt("var"); (void)v8614;
const BV v8615=x_key; (void)v8615;
const BV v8616=b_concat(v8614,v8615); (void)v8616;
const BV v8617=f_number(v8613, v8616); (void)v8617;
const BV v8618=b_num("0"); (void)v8618;
const BV v8619=bb(b_cmp(v8617,v8618)==0); (void)v8619;
if(v8619.i){
const BV v8620=x_c; (void)v8620;
const BV v8621=bt("cannot assign to immutable binding "); (void)v8621;
const BV v8622=x_name; (void)v8622;
const BV v8623=b_concat(v8621,v8622); (void)v8623;
const BV v8624=f_reject(v8620, v8623); (void)v8624;
}
const BV v8625=x_c; (void)v8625;
const BV v8626=x_c; (void)v8626;
const BV v8627=x_key; (void)v8627;
const BV v8628=f_fact(v8626, v8627); (void)v8628;
const BV v8629=x_c; (void)v8629;
const BV v8630=x_b; (void)v8630;
const BV v8631=bt(""); (void)v8631;
const BV v8632=f_inferNode(v8629, v8630, v8631); (void)v8632;
const BV v8633=f_requireType(v8625, v8628, v8632); (void)v8633;
const BV v8634=x_c; (void)v8634;
const BV v8635=bt("moved"); (void)v8635;
const BV v8636=x_key; (void)v8636;
const BV v8637=b_concat(v8635,v8636); (void)v8637;
const BV v8638=b_num("0"); (void)v8638;
const BV v8639=f_mark(v8634, v8637, v8638); (void)v8639;
}else{
const BV v8640=x_kind; (void)v8640;
const BV v8641=bt("DerefAssignStmt"); (void)v8641;
const BV v8642=bb(b_cmp(v8640,v8641)==0); (void)v8642;
if(v8642.i){
const BV v8643=x_c; (void)v8643;
const BV v8644=x_a; (void)v8644;
const BV v8645=bt(""); (void)v8645;
const BV v8646=f_inferNode(v8643, v8644, v8645); (void)v8646;
BV x_raw=v8646; (void)x_raw;
const BV v8647=x_raw; (void)v8647;
const BV v8648=f_baseType(v8647); (void)v8648;
const BV v8649=bt("Ref"); (void)v8649;
const BV v8650=bb(b_cmp(v8648,v8649)==0); (void)v8650;
if(v8650.i){
const BV v8651=x_c; (void)v8651;
const BV v8652=bt("cannot assign through immutable reference"); (void)v8652;
const BV v8653=f_reject(v8651, v8652); (void)v8653;
}
const BV v8654=x_raw; (void)v8654;
const BV v8655=f_baseType(v8654); (void)v8655;
const BV v8656=bt("MutRef"); (void)v8656;
const BV v8657=bb(b_cmp(v8655,v8656)!=0); (void)v8657;
BV v8658=v8657;
if(!v8657.i){
const BV v8659=x_raw; (void)v8659;
const BV v8660=f_typeCount(v8659); (void)v8660;
const BV v8661=b_num("1"); (void)v8661;
const BV v8662=bb(b_cmp(v8660,v8661)!=0); (void)v8662;
v8658=v8662;}
const BV v8663=v8658; (void)v8663;
if(v8663.i){
const BV v8664=x_c; (void)v8664;
const BV v8665=bt("assignment target must be a mutable reference"); (void)v8665;
const BV v8666=f_reject(v8664, v8665); (void)v8666;
}
const BV v8667=x_c; (void)v8667;
const BV v8668=x_raw; (void)v8668;
const BV v8669=b_num("0"); (void)v8669;
const BV v8670=f_typeArg(v8668, v8669); (void)v8670;
const BV v8671=x_c; (void)v8671;
const BV v8672=x_b; (void)v8672;
const BV v8673=bt(""); (void)v8673;
const BV v8674=f_inferNode(v8671, v8672, v8673); (void)v8674;
const BV v8675=f_requireType(v8667, v8670, v8674); (void)v8675;
}else{
const BV v8676=x_kind; (void)v8676;
const BV v8677=bt("IndexAssignStmt"); (void)v8677;
const BV v8678=bb(b_cmp(v8676,v8677)==0); (void)v8678;
BV v8679=v8678;
if(!v8678.i){
const BV v8680=x_kind; (void)v8680;
const BV v8681=bt("FieldAssignStmt"); (void)v8681;
const BV v8682=bb(b_cmp(v8680,v8681)==0); (void)v8682;
v8679=v8682;}
const BV v8683=v8679; (void)v8683;
if(v8683.i){
const BV v8684=x_c; (void)v8684;
const BV v8685=x_a; (void)v8685;
const BV v8686=x_b; (void)v8686;
const BV v8687=x_kind; (void)v8687;
const BV v8688=bt("FieldAssignStmt"); (void)v8688;
const BV v8689=bb(b_cmp(v8687,v8688)==0); (void)v8689;
const BV v8690=f_assignPart(v8684, v8685, v8686, v8689); (void)v8690;
}else{
const BV v8691=x_kind; (void)v8691;
const BV v8692=bt("ExprStmt"); (void)v8692;
const BV v8693=bb(b_cmp(v8691,v8692)==0); (void)v8693;
if(v8693.i){
const BV v8694=x_c; (void)v8694;
const BV v8695=x_a; (void)v8695;
const BV v8696=bt(""); (void)v8696;
const BV v8697=f_inferNode(v8694, v8695, v8696); (void)v8697;
}else{
const BV v8698=x_kind; (void)v8698;
const BV v8699=bt("ReturnStmt"); (void)v8699;
const BV v8700=bb(b_cmp(v8698,v8699)==0); (void)v8700;
if(v8700.i){
const BV v8701=x_c; (void)v8701;
const BV v8702=x_a; (void)v8702;
const BV v8703=bt(""); (void)v8703;
const BV v8704=f_inferNode(v8701, v8702, v8703); (void)v8704;
BV x_actual=v8704; (void)x_actual;
const BV v8705=x_c; (void)v8705;
const BV v8706=b_field(v8705,5); (void)v8706;
const BV v8707=bt(""); (void)v8707;
const BV v8708=bb(b_cmp(v8706,v8707)==0); (void)v8708;
if(v8708.i){
const BV v8709=bt("return"); (void)v8709;
const BV v8710=x_c; (void)v8710;
const BV v8711=b_field(v8710,9); (void)v8711;
const BV v8712=b_int_to_text(v8711); (void)v8712;
const BV v8713=b_concat(v8709,v8712); (void)v8713;
BV x_key=v8713; (void)x_key;
const BV v8714=x_c; (void)v8714;
const BV v8715=x_key; (void)v8715;
const BV v8716=f_fact(v8714, v8715); (void)v8716;
BV x_previous=v8716; (void)x_previous;
const BV v8717=x_previous; (void)v8717;
const BV v8718=bt(""); (void)v8718;
const BV v8719=bb(b_cmp(v8717,v8718)==0); (void)v8719;
if(v8719.i){
const BV v8720=x_c; (void)v8720;
const BV v8721=x_key; (void)v8721;
const BV v8722=x_actual; (void)v8722;
const BV v8723=f_save(v8720, v8721, v8722); (void)v8723;
}else{
const BV v8724=x_previous; (void)v8724;
const BV v8725=x_actual; (void)v8725;
const BV v8726=bb(b_cmp(v8724,v8725)!=0); (void)v8726;
BV v8727=v8726;
if(v8726.i){
const BV v8728=x_c; (void)v8728;
const BV v8729=x_c; (void)v8729;
const BV v8730=b_field(v8729,9); (void)v8730;
const BV v8731=f_tag(v8728, v8730); (void)v8731;
const BV v8732=bt("LambdaExpr"); (void)v8732;
const BV v8733=bb(b_cmp(v8731,v8732)==0); (void)v8733;
v8727=v8733;}
const BV v8734=v8727; (void)v8734;
if(v8734.i){
const BV v8735=x_c; (void)v8735;
const BV v8736=bt("lambda return statements have inconsistent types"); (void)v8736;
const BV v8737=f_reject(v8735, v8736); (void)v8737;
}else{
const BV v8738=x_c; (void)v8738;
const BV v8739=x_previous; (void)v8739;
const BV v8740=x_actual; (void)v8740;
const BV v8741=f_requireType(v8738, v8739, v8740); (void)v8741;
}
}
}else{
const BV v8742=x_c; (void)v8742;
const BV v8743=x_c; (void)v8743;
const BV v8744=b_field(v8743,5); (void)v8744;
const BV v8745=x_actual; (void)v8745;
const BV v8746=f_requireType(v8742, v8744, v8745); (void)v8746;
}
}else{
const BV v8747=x_kind; (void)v8747;
const BV v8748=bt("IfStmt"); (void)v8748;
const BV v8749=bb(b_cmp(v8747,v8748)==0); (void)v8749;
BV v8750=v8749;
if(!v8749.i){
const BV v8751=x_kind; (void)v8751;
const BV v8752=bt("TryCatchStmt"); (void)v8752;
const BV v8753=bb(b_cmp(v8751,v8752)==0); (void)v8753;
v8750=v8753;}
const BV v8754=v8750; (void)v8754;
if(v8754.i){
const BV v8755=x_kind; (void)v8755;
const BV v8756=bt("IfStmt"); (void)v8756;
const BV v8757=bb(b_cmp(v8755,v8756)==0); (void)v8757;
if(v8757.i){
const BV v8758=x_c; (void)v8758;
const BV v8759=bt("Bool"); (void)v8759;
const BV v8760=x_c; (void)v8760;
const BV v8761=x_a; (void)v8761;
const BV v8762=bt(""); (void)v8762;
const BV v8763=f_inferNode(v8760, v8761, v8762); (void)v8763;
const BV v8764=f_requireType(v8758, v8759, v8763); (void)v8764;
}
const BV v8765=x_c; (void)v8765;
const BV v8766=f_snapshotMoves(v8765); (void)v8766;
BV x_start=v8766; (void)x_start;
const BV v8767=x_kind; (void)v8767;
const BV v8768=bt("IfStmt"); (void)v8768;
const BV v8769=bb(b_cmp(v8767,v8768)==0); (void)v8769;
if(v8769.i){
const BV v8770=x_c; (void)v8770;
const BV v8771=x_b; (void)v8771;
const BV v8772=f_enter(v8770, v8771); (void)v8772;
const BV v8773=x_b; (void)v8773;
const BV v8774=f_checkBlock(v8772, v8773); (void)v8774;
}else{
const BV v8775=x_c; (void)v8775;
const BV v8776=x_a; (void)v8776;
const BV v8777=f_enter(v8775, v8776); (void)v8777;
const BV v8778=x_a; (void)v8778;
const BV v8779=f_checkBlock(v8777, v8778); (void)v8779;
}
const BV v8780=x_c; (void)v8780;
const BV v8781=x_start; (void)v8781;
const BV v8782=f_parkMoves(v8780, v8781); (void)v8782;
const BV v8783=x_c; (void)v8783;
const BV v8784=x_d; (void)v8784;
const BV v8785=f_tag(v8783, v8784); (void)v8785;
const BV v8786=bt("Block"); (void)v8786;
const BV v8787=bb(b_cmp(v8785,v8786)==0); (void)v8787;
if(v8787.i){
const BV v8788=x_c; (void)v8788;
const BV v8789=x_d; (void)v8789;
const BV v8790=f_enter(v8788, v8789); (void)v8790;
BV x_other=v8790; (void)x_other;
const BV v8791=x_kind; (void)v8791;
const BV v8792=bt("TryCatchStmt"); (void)v8792;
const BV v8793=bb(b_cmp(v8791,v8792)==0); (void)v8793;
if(v8793.i){
const BV v8794=x_other; (void)v8794;
const BV v8795=x_c; (void)v8795;
const BV v8796=b_field(v8795,0); (void)v8796;
const BV v8797=x_b; (void)v8797;
const BV v8798=b_at(v8796,v8797); (void)v8798;
const BV v8799=bt("Text"); (void)v8799;
const BV v8800=bb(0); (void)v8800;
const BV v8801=f_bind(v8794, v8798, v8799, v8800); (void)v8801;
}
const BV v8802=x_other; (void)v8802;
const BV v8803=x_d; (void)v8803;
const BV v8804=f_checkBlock(v8802, v8803); (void)v8804;
const BV v8805=x_c; (void)v8805;
const BV v8806=x_start; (void)v8806;
const BV v8807=f_parkMoves(v8805, v8806); (void)v8807;
}
const BV v8808=x_c; (void)v8808;
const BV v8809=x_start; (void)v8809;
const BV v8810=f_joinMoves(v8808, v8809); (void)v8810;
}else{
const BV v8811=x_kind; (void)v8811;
const BV v8812=bt("ForStmt"); (void)v8812;
const BV v8813=bb(b_cmp(v8811,v8812)==0); (void)v8813;
BV v8814=v8813;
if(!v8813.i){
const BV v8815=x_kind; (void)v8815;
const BV v8816=bt("WhileStmt"); (void)v8816;
const BV v8817=bb(b_cmp(v8815,v8816)==0); (void)v8817;
v8814=v8817;}
const BV v8818=v8814; (void)v8818;
BV v8819=v8818;
if(!v8818.i){
const BV v8820=x_kind; (void)v8820;
const BV v8821=bt("DoWhileStmt"); (void)v8821;
const BV v8822=bb(b_cmp(v8820,v8821)==0); (void)v8822;
v8819=v8822;}
const BV v8823=v8819; (void)v8823;
if(v8823.i){
const BV v8824=x_c; (void)v8824;
const BV v8825=x_n; (void)v8825;
const BV v8826=f_enter(v8824, v8825); (void)v8826;
BV x_inner=v8826; (void)x_inner;
const BV v8827=x_c; (void)v8827;
const BV v8828=b_field(v8827,7); (void)v8828;
const BV v8829=b_num("1"); (void)v8829;
const BV v8830=bi((int32_t)((uint32_t)v8828.i+(uint32_t)v8829.i)); (void)v8830;
x_inner=b_with(x_inner,7,v8830);
const BV v8831=x_kind; (void)v8831;
const BV v8832=bt("ForStmt"); (void)v8832;
const BV v8833=bb(b_cmp(v8831,v8832)==0); (void)v8833;
if(v8833.i){
const BV v8834=x_c; (void)v8834;
const BV v8835=x_b; (void)v8835;
const BV v8836=bt(""); (void)v8836;
const BV v8837=f_inferNode(v8834, v8835, v8836); (void)v8837;
BV x_ty=v8837; (void)x_ty;
const BV v8838=x_ty; (void)v8838;
const BV v8839=f_baseType(v8838); (void)v8839;
const BV v8840=bt("Range"); (void)v8840;
const BV v8841=bb(b_cmp(v8839,v8840)!=0); (void)v8841;
BV v8842=v8841;
if(v8841.i){
const BV v8843=x_ty; (void)v8843;
const BV v8844=f_baseType(v8843); (void)v8844;
const BV v8845=bt("Array"); (void)v8845;
const BV v8846=bb(b_cmp(v8844,v8845)!=0); (void)v8846;
v8842=v8846;}
const BV v8847=v8842; (void)v8847;
BV v8848=v8847;
if(!v8847.i){
const BV v8849=x_ty; (void)v8849;
const BV v8850=f_typeCount(v8849); (void)v8850;
const BV v8851=b_num("1"); (void)v8851;
const BV v8852=bb(b_cmp(v8850,v8851)!=0); (void)v8852;
v8848=v8852;}
const BV v8853=v8848; (void)v8853;
if(v8853.i){
const BV v8854=x_c; (void)v8854;
const BV v8855=bt("for-in expects Array<T> or Range<Int32>"); (void)v8855;
const BV v8856=f_reject(v8854, v8855); (void)v8856;
}
const BV v8857=x_inner; (void)v8857;
const BV v8858=x_name; (void)v8858;
const BV v8859=x_ty; (void)v8859;
const BV v8860=b_num("0"); (void)v8860;
const BV v8861=f_typeArg(v8859, v8860); (void)v8861;
const BV v8862=bb(0); (void)v8862;
const BV v8863=f_bind(v8857, v8858, v8861, v8862); (void)v8863;
const BV v8864=x_inner; (void)v8864;
const BV v8865=x_d; (void)v8865;
const BV v8866=f_checkBlock(v8864, v8865); (void)v8866;
}else{
const BV v8867=x_kind; (void)v8867;
const BV v8868=bt("WhileStmt"); (void)v8868;
const BV v8869=bb(b_cmp(v8867,v8868)==0); (void)v8869;
if(v8869.i){
const BV v8870=x_c; (void)v8870;
const BV v8871=bt("Bool"); (void)v8871;
const BV v8872=x_c; (void)v8872;
const BV v8873=x_a; (void)v8873;
const BV v8874=bt(""); (void)v8874;
const BV v8875=f_inferNode(v8872, v8873, v8874); (void)v8875;
const BV v8876=f_requireType(v8870, v8871, v8875); (void)v8876;
const BV v8877=x_inner; (void)v8877;
const BV v8878=x_b; (void)v8878;
const BV v8879=f_checkBlock(v8877, v8878); (void)v8879;
}else{
const BV v8880=x_inner; (void)v8880;
const BV v8881=x_a; (void)v8881;
const BV v8882=f_checkBlock(v8880, v8881); (void)v8882;
const BV v8883=x_c; (void)v8883;
const BV v8884=bt("Bool"); (void)v8884;
const BV v8885=x_inner; (void)v8885;
const BV v8886=x_b; (void)v8886;
const BV v8887=bt(""); (void)v8887;
const BV v8888=f_inferNode(v8885, v8886, v8887); (void)v8888;
const BV v8889=f_requireType(v8883, v8884, v8888); (void)v8889;
}
}
}else{
const BV v8890=x_kind; (void)v8890;
const BV v8891=bt("BreakStmt"); (void)v8891;
const BV v8892=bb(b_cmp(v8890,v8891)==0); (void)v8892;
BV v8893=v8892;
if(!v8892.i){
const BV v8894=x_kind; (void)v8894;
const BV v8895=bt("ContinueStmt"); (void)v8895;
const BV v8896=bb(b_cmp(v8894,v8895)==0); (void)v8896;
v8893=v8896;}
const BV v8897=v8893; (void)v8897;
if(v8897.i){
const BV v8898=x_c; (void)v8898;
const BV v8899=b_field(v8898,7); (void)v8899;
const BV v8900=b_num("0"); (void)v8900;
const BV v8901=bb(b_cmp(v8899,v8900)==0); (void)v8901;
if(v8901.i){
const BV v8902=x_kind; (void)v8902;
const BV v8903=bt("BreakStmt"); (void)v8903;
const BV v8904=bb(b_cmp(v8902,v8903)==0); (void)v8904;
if(v8904.i){
const BV v8905=x_c; (void)v8905;
const BV v8906=bt("break is only valid inside a loop"); (void)v8906;
const BV v8907=f_reject(v8905, v8906); (void)v8907;
}else{
const BV v8908=x_c; (void)v8908;
const BV v8909=bt("continue is only valid inside a loop"); (void)v8909;
const BV v8910=f_reject(v8908, v8909); (void)v8910;
}
}
}else{
const BV v8911=x_kind; (void)v8911;
const BV v8912=bt("MatchStmt"); (void)v8912;
const BV v8913=bb(b_cmp(v8911,v8912)==0); (void)v8913;
if(v8913.i){
const BV v8914=x_c; (void)v8914;
const BV v8915=x_n; (void)v8915;
const BV v8916=bb(0); (void)v8916;
const BV v8917=f_checkMatch(v8914, v8915, v8916); (void)v8917;
}else{
const BV v8918=x_kind; (void)v8918;
const BV v8919=bt("SelectStmt"); (void)v8919;
const BV v8920=bb(b_cmp(v8918,v8919)==0); (void)v8920;
if(v8920.i){
const BV v8921=x_c; (void)v8921;
const BV v8922=x_a; (void)v8922;
const BV v8923=x_b; (void)v8923;
const BV v8924=f_checkSelect(v8921, v8922, v8923); (void)v8924;
}else{
const BV v8925=x_kind; (void)v8925;
const BV v8926=bt("DeferStmt"); (void)v8926;
const BV v8927=bb(b_cmp(v8925,v8926)==0); (void)v8927;
BV v8928=v8927;
if(!v8927.i){
const BV v8929=x_kind; (void)v8929;
const BV v8930=bt("SpawnStmt"); (void)v8930;
const BV v8931=bb(b_cmp(v8929,v8930)==0); (void)v8931;
v8928=v8931;}
const BV v8932=v8928; (void)v8932;
if(v8932.i){
const BV v8933=x_kind; (void)v8933;
const BV v8934=bt("SpawnStmt"); (void)v8934;
const BV v8935=bb(b_cmp(v8933,v8934)==0); (void)v8935;
if(v8935.i){
const BV v8936=x_c; (void)v8936;
const BV v8937=bt("concurrency"); (void)v8937;
const BV v8938=f_requireEffect(v8936, v8937); (void)v8938;
const BV v8939=bt("local"); (void)v8939;
const BV v8940=x_n; (void)v8940;
const BV v8941=b_int_to_text(v8940); (void)v8941;
const BV v8942=b_concat(v8939,v8941); (void)v8942;
const BV v8943=bt(":"); (void)v8943;
const BV v8944=b_concat(v8942,v8943); (void)v8944;
BV x_prefix=v8944; (void)x_prefix;
const BV v8945=x_c; (void)v8945;
const BV v8946=x_a; (void)v8946;
const BV v8947=x_prefix; (void)v8947;
const BV v8948=bb(1); (void)v8948;
const BV v8949=f_captures(v8945, v8946, v8947, v8948); (void)v8949;
const BV v8950=x_c; (void)v8950;
const BV v8951=x_a; (void)v8951;
const BV v8952=x_prefix; (void)v8952;
const BV v8953=bb(0); (void)v8953;
const BV v8954=f_captures(v8950, v8951, v8952, v8953); (void)v8954;
const BV v8955=x_c; (void)v8955;
const BV v8956=x_prefix; (void)v8956;
const BV v8957=f_fact(v8955, v8956); (void)v8957;
BV x_blocked=v8957; (void)x_blocked;
const BV v8958=x_blocked; (void)v8958;
const BV v8959=bt(""); (void)v8959;
const BV v8960=bb(b_cmp(v8958,v8959)!=0); (void)v8960;
if(v8960.i){
const BV v8961=x_c; (void)v8961;
const BV v8962=bt("spawn cannot capture mutable "); (void)v8962;
const BV v8963=x_blocked; (void)v8963;
const BV v8964=b_concat(v8962,v8963); (void)v8964;
const BV v8965=bt(": use Channel, Mutex, Atomic, or CancelToken"); (void)v8965;
const BV v8966=b_concat(v8964,v8965); (void)v8966;
const BV v8967=f_reject(v8961, v8966); (void)v8967;
}
}
const BV v8968=x_c; (void)v8968;
const BV v8969=x_n; (void)v8969;
const BV v8970=f_enter(v8968, v8969); (void)v8970;
const BV v8971=x_a; (void)v8971;
const BV v8972=f_checkBlock(v8970, v8971); (void)v8972;
}else{
const BV v8973=x_c; (void)v8973;
const BV v8974=bt("unsupported statement "); (void)v8974;
const BV v8975=x_kind; (void)v8975;
const BV v8976=b_concat(v8974,v8975); (void)v8976;
const BV v8977=f_reject(v8973, v8976); (void)v8977;
}
}
}
}
}
}
}
}
}
}
}
}
}
return bi(0);}
BV f_checkBlock(BV x_c, BV x_body){
(void)x_c;
(void)x_body;
const BV v8978=x_c; (void)v8978;
const BV v8979=x_c; (void)v8979;
const BV v8980=x_body; (void)v8980;
const BV v8981=b_num("1"); (void)v8981;
const BV v8982=f_child(v8979, v8980, v8981); (void)v8982;
const BV v8983=b_num("0"); (void)v8983;
const BV v8984=f_child(v8978, v8982, v8983); (void)v8984;
BV x_item=v8984; (void)x_item;
for(;;){
const BV v8985=x_item; (void)v8985;
const BV v8986=b_num("0"); (void)v8986;
const BV v8987=bb(b_cmp(v8985,v8986)!=0); (void)v8987;
BV v8988=v8987;
if(v8987.i){
const BV v8989=x_c; (void)v8989;
const BV v8990=b_field(v8989,3); (void)v8990;
const BV v8991=bt("!"); (void)v8991;
const BV v8992=b_at(v8990,v8991); (void)v8992;
const BV v8993=bt(""); (void)v8993;
const BV v8994=bb(b_cmp(v8992,v8993)==0); (void)v8994;
v8988=v8994;}
const BV v8995=v8988; (void)v8995;
if(!v8995.i)break;
const BV v8996=x_c; (void)v8996;
const BV v8997=x_item; (void)v8997;
const BV v8998=f_checkStatement(v8996, v8997); (void)v8998;
const BV v8999=x_c; (void)v8999;
const BV v9000=x_item; (void)v9000;
const BV v9001=f_sibling(v8999, v9000); (void)v9001;
x_item=v9001;
}
return bi(0);}
BV f_pendingError(BV x_c, BV x_message){
(void)x_c;
(void)x_message;
const BV v9002=x_c; (void)v9002;
const BV v9003=bt("pending"); (void)v9003;
const BV v9004=f_fact(v9002, v9003); (void)v9004;
const BV v9005=bt(""); (void)v9005;
const BV v9006=bb(b_cmp(v9004,v9005)==0); (void)v9006;
if(v9006.i){
const BV v9007=x_c; (void)v9007;
const BV v9008=bt("pending"); (void)v9008;
const BV v9009=x_message; (void)v9009;
const BV v9010=f_save(v9007, v9008, v9009); (void)v9010;
}
return bi(0);}
BV f_cycleFrom(BV x_c, BV x_edges, BV x_name){
(void)x_c;
(void)x_edges;
(void)x_name;
const BV v9011=bt("visit"); (void)v9011;
const BV v9012=x_edges; (void)v9012;
const BV v9013=b_int_to_text(v9012); (void)v9013;
const BV v9014=b_concat(v9011,v9013); (void)v9014;
const BV v9015=bt(":"); (void)v9015;
const BV v9016=b_concat(v9014,v9015); (void)v9016;
const BV v9017=x_name; (void)v9017;
const BV v9018=b_concat(v9016,v9017); (void)v9018;
BV x_key=v9018; (void)x_key;
const BV v9019=x_c; (void)v9019;
const BV v9020=x_key; (void)v9020;
const BV v9021=f_number(v9019, v9020); (void)v9021;
BV x_color=v9021; (void)x_color;
const BV v9022=x_color; (void)v9022;
const BV v9023=b_num("0"); (void)v9023;
const BV v9024=bb(b_cmp(v9022,v9023)!=0); (void)v9024;
if(v9024.i){
const BV v9025=x_color; (void)v9025;
const BV v9026=b_num("1"); (void)v9026;
const BV v9027=bb(b_cmp(v9025,v9026)==0); (void)v9027;
return v9027;
}
const BV v9028=x_c; (void)v9028;
const BV v9029=x_key; (void)v9029;
const BV v9030=b_num("1"); (void)v9030;
const BV v9031=f_mark(v9028, v9029, v9030); (void)v9031;
const BV v9032=x_c; (void)v9032;
const BV v9033=x_edges; (void)v9033;
const BV v9034=b_num("0"); (void)v9034;
const BV v9035=f_child(v9032, v9033, v9034); (void)v9035;
BV x_edge=v9035; (void)x_edge;
for(;;){
const BV v9036=x_edge; (void)v9036;
const BV v9037=b_num("0"); (void)v9037;
const BV v9038=bb(b_cmp(v9036,v9037)!=0); (void)v9038;
if(!v9038.i)break;
const BV v9039=x_c; (void)v9039;
const BV v9040=x_edge; (void)v9040;
const BV v9041=f_tag(v9039, v9040); (void)v9041;
const BV v9042=x_name; (void)v9042;
const BV v9043=bb(b_cmp(v9041,v9042)==0); (void)v9043;
BV v9044=v9043;
if(v9043.i){
const BV v9045=x_c; (void)v9045;
const BV v9046=x_edge; (void)v9046;
const BV v9047=b_num("2"); (void)v9047;
const BV v9048=f_atom(v9045, v9046, v9047); (void)v9048;
const BV v9049=bt("false"); (void)v9049;
const BV v9050=bb(b_cmp(v9048,v9049)==0); (void)v9050;
v9044=v9050;}
const BV v9051=v9044; (void)v9051;
if(v9051.i){
const BV v9052=x_c; (void)v9052;
const BV v9053=x_edges; (void)v9053;
const BV v9054=x_c; (void)v9054;
const BV v9055=x_edge; (void)v9055;
const BV v9056=b_num("1"); (void)v9056;
const BV v9057=f_atom(v9054, v9055, v9056); (void)v9057;
const BV v9058=f_cycleFrom(v9052, v9053, v9057); (void)v9058;
if(v9058.i){
const BV v9059=bb(1); (void)v9059;
return v9059;
}
}
const BV v9060=x_c; (void)v9060;
const BV v9061=x_edge; (void)v9061;
const BV v9062=f_sibling(v9060, v9061); (void)v9062;
x_edge=v9062;
}
const BV v9063=x_c; (void)v9063;
const BV v9064=x_key; (void)v9064;
const BV v9065=b_num("2"); (void)v9065;
const BV v9066=f_mark(v9063, v9064, v9065); (void)v9066;
const BV v9067=bb(0); (void)v9067;
return v9067;
return bi(0);}
BV f_checkEdges(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v9068=x_c; (void)v9068;
const BV v9069=x_n; (void)v9069;
const BV v9070=b_num("2"); (void)v9070;
const BV v9071=f_child(v9068, v9069, v9070); (void)v9071;
BV x_edges=v9071; (void)x_edges;
const BV v9072=x_c; (void)v9072;
const BV v9073=x_n; (void)v9073;
const BV v9074=b_num("1"); (void)v9074;
const BV v9075=f_atom(v9072, v9073, v9074); (void)v9075;
BV x_name=v9075; (void)x_name;
const BV v9076=x_c; (void)v9076;
const BV v9077=x_edges; (void)v9077;
const BV v9078=b_num("0"); (void)v9078;
const BV v9079=f_child(v9076, v9077, v9078); (void)v9079;
BV x_e=v9079; (void)x_e;
for(;;){
const BV v9080=x_e; (void)v9080;
const BV v9081=b_num("0"); (void)v9081;
const BV v9082=bb(b_cmp(v9080,v9081)!=0); (void)v9082;
if(!v9082.i)break;
const BV v9083=x_c; (void)v9083;
const BV v9084=x_e; (void)v9084;
const BV v9085=f_tag(v9083, v9084); (void)v9085;
BV x_src=v9085; (void)x_src;
const BV v9086=x_c; (void)v9086;
const BV v9087=x_e; (void)v9087;
const BV v9088=b_num("1"); (void)v9088;
const BV v9089=f_atom(v9086, v9087, v9088); (void)v9089;
BV x_dst=v9089; (void)x_dst;
const BV v9090=x_src; (void)v9090;
const BV v9091=bt(" -> "); (void)v9091;
const BV v9092=b_concat(v9090,v9091); (void)v9092;
const BV v9093=x_dst; (void)v9093;
const BV v9094=b_concat(v9092,v9093); (void)v9094;
BV x_label=v9094; (void)x_label;
const BV v9095=bt("edge"); (void)v9095;
const BV v9096=x_n; (void)v9096;
const BV v9097=b_int_to_text(v9096); (void)v9097;
const BV v9098=b_concat(v9095,v9097); (void)v9098;
const BV v9099=bt(":"); (void)v9099;
const BV v9100=b_concat(v9098,v9099); (void)v9100;
const BV v9101=x_label; (void)v9101;
const BV v9102=b_concat(v9100,v9101); (void)v9102;
BV x_key=v9102; (void)x_key;
const BV v9103=x_c; (void)v9103;
const BV v9104=bt("stage:"); (void)v9104;
const BV v9105=x_src; (void)v9105;
const BV v9106=b_concat(v9104,v9105); (void)v9106;
const BV v9107=f_number(v9103, v9106); (void)v9107;
const BV v9108=b_num("0"); (void)v9108;
const BV v9109=bb(b_cmp(v9107,v9108)==0); (void)v9109;
BV v9110=v9109;
if(!v9109.i){
const BV v9111=x_c; (void)v9111;
const BV v9112=bt("stage:"); (void)v9112;
const BV v9113=x_dst; (void)v9113;
const BV v9114=b_concat(v9112,v9113); (void)v9114;
const BV v9115=f_number(v9111, v9114); (void)v9115;
const BV v9116=b_num("0"); (void)v9116;
const BV v9117=bb(b_cmp(v9115,v9116)==0); (void)v9117;
v9110=v9117;}
const BV v9118=v9110; (void)v9118;
if(v9118.i){
const BV v9119=x_c; (void)v9119;
const BV v9120=bt("pipeline edge "); (void)v9120;
const BV v9121=x_label; (void)v9121;
const BV v9122=b_concat(v9120,v9121); (void)v9122;
const BV v9123=bt(" references unknown stage"); (void)v9123;
const BV v9124=b_concat(v9122,v9123); (void)v9124;
const BV v9125=f_pendingError(v9119, v9124); (void)v9125;
}
const BV v9126=x_c; (void)v9126;
const BV v9127=x_key; (void)v9127;
const BV v9128=f_number(v9126, v9127); (void)v9128;
const BV v9129=b_num("0"); (void)v9129;
const BV v9130=bb(b_cmp(v9128,v9129)!=0); (void)v9130;
if(v9130.i){
const BV v9131=x_c; (void)v9131;
const BV v9132=bt("pipeline "); (void)v9132;
const BV v9133=x_name; (void)v9133;
const BV v9134=b_concat(v9132,v9133); (void)v9134;
const BV v9135=bt(" repeats edge "); (void)v9135;
const BV v9136=b_concat(v9134,v9135); (void)v9136;
const BV v9137=x_label; (void)v9137;
const BV v9138=b_concat(v9136,v9137); (void)v9138;
const BV v9139=f_pendingError(v9131, v9138); (void)v9139;
}
const BV v9140=x_c; (void)v9140;
const BV v9141=x_key; (void)v9141;
const BV v9142=b_num("1"); (void)v9142;
const BV v9143=f_mark(v9140, v9141, v9142); (void)v9143;
const BV v9144=x_c; (void)v9144;
const BV v9145=x_e; (void)v9145;
const BV v9146=f_sibling(v9144, v9145); (void)v9146;
x_e=v9146;
}
const BV v9147=x_c; (void)v9147;
const BV v9148=x_edges; (void)v9148;
const BV v9149=b_num("0"); (void)v9149;
const BV v9150=f_child(v9147, v9148, v9149); (void)v9150;
x_e=v9150;
for(;;){
const BV v9151=x_e; (void)v9151;
const BV v9152=b_num("0"); (void)v9152;
const BV v9153=bb(b_cmp(v9151,v9152)!=0); (void)v9153;
if(!v9153.i)break;
const BV v9154=x_c; (void)v9154;
const BV v9155=x_edges; (void)v9155;
const BV v9156=x_c; (void)v9156;
const BV v9157=x_e; (void)v9157;
const BV v9158=f_tag(v9156, v9157); (void)v9158;
const BV v9159=f_cycleFrom(v9154, v9155, v9158); (void)v9159;
if(v9159.i){
const BV v9160=x_c; (void)v9160;
const BV v9161=bt("pipeline "); (void)v9161;
const BV v9162=x_name; (void)v9162;
const BV v9163=b_concat(v9161,v9162); (void)v9163;
const BV v9164=bt(" contains a cycle; declare feedback before enabling it"); (void)v9164;
const BV v9165=b_concat(v9163,v9164); (void)v9165;
const BV v9166=f_pendingError(v9160, v9165); (void)v9166;
return bi(0);
}
const BV v9167=x_c; (void)v9167;
const BV v9168=x_e; (void)v9168;
const BV v9169=f_sibling(v9167, v9168); (void)v9169;
x_e=v9169;
}
return bi(0);}
BV f_pipelineCall(BV x_c, BV x_n, BV x_args){
(void)x_c;
(void)x_n;
(void)x_args;
const BV v9170=x_c; (void)v9170;
const BV v9171=x_n; (void)v9171;
const BV v9172=b_num("2"); (void)v9172;
const BV v9173=f_child(v9170, v9171, v9172); (void)v9173;
BV x_edges=v9173; (void)x_edges;
const BV v9174=x_c; (void)v9174;
const BV v9175=x_n; (void)v9175;
const BV v9176=b_num("1"); (void)v9176;
const BV v9177=f_atom(v9174, v9175, v9176); (void)v9177;
BV x_name=v9177; (void)x_name;
const BV v9178=b_map(); (void)v9178;
const BV v9179=bt(""); (void)v9179;
const BV v9180=bb(1); (void)v9180;
b_put(v9178,v9179,v9180);
BV x_seen=v9178; (void)x_seen;
const BV v9181=bt(""); (void)v9181;
BV x_external=v9181; (void)x_external;
const BV v9182=x_c; (void)v9182;
const BV v9183=x_edges; (void)v9183;
const BV v9184=b_num("0"); (void)v9184;
const BV v9185=f_child(v9182, v9183, v9184); (void)v9185;
BV x_e=v9185; (void)x_e;
for(;;){
const BV v9186=x_e; (void)v9186;
const BV v9187=b_num("0"); (void)v9187;
const BV v9188=bb(b_cmp(v9186,v9187)!=0); (void)v9188;
if(!v9188.i)break;
const BV v9190=b_num("0"); (void)v9190;
const BV v9191=b_num("2"); (void)v9191;
for(int v9189=v9190.i;v9189<v9191.i;v9189++){
BV x_side=bi(v9189); (void)x_side;
const BV v9192=x_c; (void)v9192;
const BV v9193=x_e; (void)v9193;
const BV v9194=x_side; (void)v9194;
const BV v9195=f_atom(v9192, v9193, v9194); (void)v9195;
BV x_title=v9195; (void)x_title;
const BV v9196=x_seen; (void)v9196;
const BV v9197=x_title; (void)v9197;
const BV v9198=b_map_contains(v9196, v9197); (void)v9198;
if(v9198.i){
continue;
}
const BV v9199=x_seen; (void)v9199;
const BV v9200=x_title; (void)v9200;
const BV v9201=bb(1); (void)v9201;
b_put(v9199,v9200,v9201);
const BV v9202=x_c; (void)v9202;
const BV v9203=bt("stage:"); (void)v9203;
const BV v9204=x_title; (void)v9204;
const BV v9205=b_concat(v9203,v9204); (void)v9205;
const BV v9206=f_number(v9202, v9205); (void)v9206;
BV x_decl=v9206; (void)x_decl;
const BV v9207=x_decl; (void)v9207;
const BV v9208=b_num("0"); (void)v9208;
const BV v9209=bb(b_cmp(v9207,v9208)==0); (void)v9209;
if(v9209.i){
const BV v9210=x_c; (void)v9210;
const BV v9211=x_c; (void)v9211;
const BV v9212=bt("pending"); (void)v9212;
const BV v9213=f_fact(v9211, v9212); (void)v9213;
const BV v9214=f_reject(v9210, v9213); (void)v9214;
return v9214;
}
const BV v9215=x_c; (void)v9215;
const BV v9216=x_decl; (void)v9216;
const BV v9217=f_recordCall(v9215, v9216); (void)v9217;
const BV v9218=x_c; (void)v9218;
const BV v9219=x_decl; (void)v9219;
const BV v9220=b_num("4"); (void)v9220;
const BV v9221=f_child(v9218, v9219, v9220); (void)v9221;
BV x_fx=v9221; (void)x_fx;
const BV v9223=b_num("0"); (void)v9223;
const BV v9224=x_c; (void)v9224;
const BV v9225=x_fx; (void)v9225;
const BV v9226=f_arity(v9224, v9225); (void)v9226;
for(int v9222=v9223.i;v9222<v9226.i;v9222++){
BV x_i=bi(v9222); (void)x_i;
const BV v9227=x_c; (void)v9227;
const BV v9228=x_c; (void)v9228;
const BV v9229=x_fx; (void)v9229;
const BV v9230=x_i; (void)v9230;
const BV v9231=f_atom(v9228, v9229, v9230); (void)v9231;
const BV v9232=f_requireEffect(v9227, v9231); (void)v9232;
}
const BV v9233=x_c; (void)v9233;
const BV v9234=x_decl; (void)v9234;
const BV v9235=b_num("2"); (void)v9235;
const BV v9236=f_child(v9233, v9234, v9235); (void)v9236;
BV x_params=v9236; (void)x_params;
const BV v9237=b_num("0"); (void)v9237;
BV x_count=v9237; (void)x_count;
const BV v9239=b_num("0"); (void)v9239;
const BV v9240=b_num("2"); (void)v9240;
for(int v9238=v9239.i;v9238<v9240.i;v9238++){
BV x_passIndex=bi(v9238); (void)x_passIndex;
const BV v9241=x_c; (void)v9241;
const BV v9242=x_edges; (void)v9242;
const BV v9243=b_num("0"); (void)v9243;
const BV v9244=f_child(v9241, v9242, v9243); (void)v9244;
BV x_edge=v9244; (void)x_edge;
const BV v9245=b_num("0"); (void)v9245;
BV x_index=v9245; (void)x_index;
for(;;){
const BV v9246=x_edge; (void)v9246;
const BV v9247=b_num("0"); (void)v9247;
const BV v9248=bb(b_cmp(v9246,v9247)!=0); (void)v9248;
if(!v9248.i)break;
const BV v9249=x_c; (void)v9249;
const BV v9250=x_edge; (void)v9250;
const BV v9251=b_num("1"); (void)v9251;
const BV v9252=x_passIndex; (void)v9252;
const BV v9253=bi((int32_t)((uint32_t)v9251.i-(uint32_t)v9252.i)); (void)v9253;
const BV v9254=f_atom(v9249, v9250, v9253); (void)v9254;
const BV v9255=x_title; (void)v9255;
const BV v9256=bb(b_cmp(v9254,v9255)==0); (void)v9256;
if(v9256.i){
const BV v9257=x_c; (void)v9257;
const BV v9258=x_c; (void)v9258;
const BV v9259=x_params; (void)v9259;
const BV v9260=x_count; (void)v9260;
const BV v9261=f_child(v9258, v9259, v9260); (void)v9261;
const BV v9262=b_num("2"); (void)v9262;
const BV v9263=f_typeAt(v9257, v9261, v9262); (void)v9263;
BV x_ty=v9263; (void)x_ty;
const BV v9264=bt("input"); (void)v9264;
BV x_direction=v9264; (void)x_direction;
const BV v9265=x_passIndex; (void)v9265;
const BV v9266=b_num("1"); (void)v9266;
const BV v9267=bb(b_cmp(v9265,v9266)==0); (void)v9267;
if(v9267.i){
const BV v9268=bt("output"); (void)v9268;
x_direction=v9268;
}
const BV v9269=x_index; (void)v9269;
const BV v9270=b_num("1"); (void)v9270;
const BV v9271=bi((int32_t)((uint32_t)v9269.i+(uint32_t)v9270.i)); (void)v9271;
x_index=v9271;
const BV v9272=x_ty; (void)v9272;
const BV v9273=bt(""); (void)v9273;
const BV v9274=bb(b_cmp(v9272,v9273)!=0); (void)v9274;
BV v9275=v9274;
if(v9274.i){
const BV v9276=x_ty; (void)v9276;
const BV v9277=f_baseType(v9276); (void)v9277;
const BV v9278=bt("Channel"); (void)v9278;
const BV v9279=bb(b_cmp(v9277,v9278)!=0); (void)v9279;
BV v9280=v9279;
if(!v9279.i){
const BV v9281=x_ty; (void)v9281;
const BV v9282=f_typeCount(v9281); (void)v9282;
const BV v9283=b_num("1"); (void)v9283;
const BV v9284=bb(b_cmp(v9282,v9283)!=0); (void)v9284;
v9280=v9284;}
const BV v9285=v9280; (void)v9285;
v9275=v9285;}
const BV v9286=v9275; (void)v9286;
if(v9286.i){
const BV v9287=x_c; (void)v9287;
const BV v9288=bt("stage "); (void)v9288;
const BV v9289=x_title; (void)v9289;
const BV v9290=b_concat(v9288,v9289); (void)v9290;
const BV v9291=bt(" "); (void)v9291;
const BV v9292=b_concat(v9290,v9291); (void)v9292;
const BV v9293=x_direction; (void)v9293;
const BV v9294=b_concat(v9292,v9293); (void)v9294;
const BV v9295=bt(" parameter "); (void)v9295;
const BV v9296=b_concat(v9294,v9295); (void)v9296;
const BV v9297=x_index; (void)v9297;
const BV v9298=b_int_to_text(v9297); (void)v9298;
const BV v9299=b_concat(v9296,v9298); (void)v9299;
const BV v9300=bt(" must be Channel<T>"); (void)v9300;
const BV v9301=b_concat(v9299,v9300); (void)v9301;
const BV v9302=f_reject(v9287, v9301); (void)v9302;
return v9302;
}
const BV v9303=x_c; (void)v9303;
const BV v9304=x_direction; (void)v9304;
const BV v9305=x_edge; (void)v9305;
const BV v9306=b_int_to_text(v9305); (void)v9306;
const BV v9307=b_concat(v9304,v9306); (void)v9307;
const BV v9308=x_ty; (void)v9308;
const BV v9309=f_save(v9303, v9307, v9308); (void)v9309;
const BV v9310=x_count; (void)v9310;
const BV v9311=b_num("1"); (void)v9311;
const BV v9312=bi((int32_t)((uint32_t)v9310.i+(uint32_t)v9311.i)); (void)v9312;
x_count=v9312;
}
const BV v9313=x_c; (void)v9313;
const BV v9314=x_edge; (void)v9314;
const BV v9315=f_sibling(v9313, v9314); (void)v9315;
x_edge=v9315;
}
}
const BV v9316=x_c; (void)v9316;
const BV v9317=x_params; (void)v9317;
const BV v9318=f_arity(v9316, v9317); (void)v9318;
const BV v9319=x_count; (void)v9319;
const BV v9320=bb(b_cmp(v9318,v9319)<0); (void)v9320;
if(v9320.i){
const BV v9321=x_c; (void)v9321;
const BV v9322=bt("stage "); (void)v9322;
const BV v9323=x_title; (void)v9323;
const BV v9324=b_concat(v9322,v9323); (void)v9324;
const BV v9325=bt(" in pipeline "); (void)v9325;
const BV v9326=b_concat(v9324,v9325); (void)v9326;
const BV v9327=x_name; (void)v9327;
const BV v9328=b_concat(v9326,v9327); (void)v9328;
const BV v9329=bt(" requires at least "); (void)v9329;
const BV v9330=b_concat(v9328,v9329); (void)v9330;
const BV v9331=x_count; (void)v9331;
const BV v9332=b_int_to_text(v9331); (void)v9332;
const BV v9333=b_concat(v9330,v9332); (void)v9333;
const BV v9334=bt(" channel parameters"); (void)v9334;
const BV v9335=b_concat(v9333,v9334); (void)v9335;
const BV v9336=f_reject(v9321, v9335); (void)v9336;
return v9336;
}
const BV v9338=x_count; (void)v9338;
const BV v9339=x_c; (void)v9339;
const BV v9340=x_params; (void)v9340;
const BV v9341=f_arity(v9339, v9340); (void)v9341;
for(int v9337=v9338.i;v9337<v9341.i;v9337++){
BV x_i=bi(v9337); (void)x_i;
const BV v9342=x_external; (void)v9342;
const BV v9343=x_c; (void)v9343;
const BV v9344=x_c; (void)v9344;
const BV v9345=x_params; (void)v9345;
const BV v9346=x_i; (void)v9346;
const BV v9347=f_child(v9344, v9345, v9346); (void)v9347;
const BV v9348=b_num("2"); (void)v9348;
const BV v9349=f_typeAt(v9343, v9347, v9348); (void)v9349;
const BV v9350=f_appendType(v9342, v9349); (void)v9350;
x_external=v9350;
}
}
const BV v9351=x_c; (void)v9351;
const BV v9352=x_e; (void)v9352;
const BV v9353=f_sibling(v9351, v9352); (void)v9353;
x_e=v9353;
}
const BV v9354=x_c; (void)v9354;
const BV v9355=x_edges; (void)v9355;
const BV v9356=b_num("0"); (void)v9356;
const BV v9357=f_child(v9354, v9355, v9356); (void)v9357;
x_e=v9357;
for(;;){
const BV v9358=x_e; (void)v9358;
const BV v9359=b_num("0"); (void)v9359;
const BV v9360=bb(b_cmp(v9358,v9359)!=0); (void)v9360;
if(!v9360.i)break;
const BV v9361=x_c; (void)v9361;
const BV v9362=bt("input"); (void)v9362;
const BV v9363=x_e; (void)v9363;
const BV v9364=b_int_to_text(v9363); (void)v9364;
const BV v9365=b_concat(v9362,v9364); (void)v9365;
const BV v9366=f_fact(v9361, v9365); (void)v9366;
const BV v9367=x_c; (void)v9367;
const BV v9368=bt("output"); (void)v9368;
const BV v9369=x_e; (void)v9369;
const BV v9370=b_int_to_text(v9369); (void)v9370;
const BV v9371=b_concat(v9368,v9370); (void)v9371;
const BV v9372=f_fact(v9367, v9371); (void)v9372;
const BV v9373=bb(b_cmp(v9366,v9372)!=0); (void)v9373;
if(v9373.i){
const BV v9374=x_c; (void)v9374;
const BV v9375=bt("pipeline "); (void)v9375;
const BV v9376=x_name; (void)v9376;
const BV v9377=b_concat(v9375,v9376); (void)v9377;
const BV v9378=bt(" edge "); (void)v9378;
const BV v9379=b_concat(v9377,v9378); (void)v9379;
const BV v9380=x_c; (void)v9380;
const BV v9381=x_e; (void)v9381;
const BV v9382=f_tag(v9380, v9381); (void)v9382;
const BV v9383=b_concat(v9379,v9382); (void)v9383;
const BV v9384=bt(" -> "); (void)v9384;
const BV v9385=b_concat(v9383,v9384); (void)v9385;
const BV v9386=x_c; (void)v9386;
const BV v9387=x_e; (void)v9387;
const BV v9388=b_num("1"); (void)v9388;
const BV v9389=f_atom(v9386, v9387, v9388); (void)v9389;
const BV v9390=b_concat(v9385,v9389); (void)v9390;
const BV v9391=bt(" has mismatched channel element types"); (void)v9391;
const BV v9392=b_concat(v9390,v9391); (void)v9392;
const BV v9393=f_reject(v9374, v9392); (void)v9393;
return v9393;
}
const BV v9394=x_c; (void)v9394;
const BV v9395=x_e; (void)v9395;
const BV v9396=f_sibling(v9394, v9395); (void)v9396;
x_e=v9396;
}
const BV v9397=bt("Args"); (void)v9397;
const BV v9398=x_external; (void)v9398;
const BV v9399=f_applied(v9397, v9398); (void)v9399;
BV x_sig=v9399; (void)x_sig;
const BV v9400=x_c; (void)v9400;
const BV v9401=x_args; (void)v9401;
const BV v9402=f_arity(v9400, v9401); (void)v9402;
const BV v9403=x_sig; (void)v9403;
const BV v9404=f_typeCount(v9403); (void)v9404;
const BV v9405=bb(b_cmp(v9402,v9404)!=0); (void)v9405;
if(v9405.i){
const BV v9406=x_c; (void)v9406;
const BV v9407=x_name; (void)v9407;
const BV v9408=bt(" expects "); (void)v9408;
const BV v9409=b_concat(v9407,v9408); (void)v9409;
const BV v9410=x_sig; (void)v9410;
const BV v9411=f_typeCount(v9410); (void)v9411;
const BV v9412=b_int_to_text(v9411); (void)v9412;
const BV v9413=b_concat(v9409,v9412); (void)v9413;
const BV v9414=bt(" arguments"); (void)v9414;
const BV v9415=b_concat(v9413,v9414); (void)v9415;
const BV v9416=f_reject(v9406, v9415); (void)v9416;
return v9416;
}
const BV v9418=b_num("0"); (void)v9418;
const BV v9419=x_c; (void)v9419;
const BV v9420=x_args; (void)v9420;
const BV v9421=f_arity(v9419, v9420); (void)v9421;
for(int v9417=v9418.i;v9417<v9421.i;v9417++){
BV x_i=bi(v9417); (void)x_i;
const BV v9422=x_c; (void)v9422;
const BV v9423=x_sig; (void)v9423;
const BV v9424=x_i; (void)v9424;
const BV v9425=f_typeArg(v9423, v9424); (void)v9425;
const BV v9426=x_c; (void)v9426;
const BV v9427=x_c; (void)v9427;
const BV v9428=x_args; (void)v9428;
const BV v9429=x_i; (void)v9429;
const BV v9430=f_child(v9427, v9428, v9429); (void)v9430;
const BV v9431=bt(""); (void)v9431;
const BV v9432=f_inferNode(v9426, v9430, v9431); (void)v9432;
const BV v9433=f_requireType(v9422, v9425, v9432); (void)v9433;
}
const BV v9434=x_c; (void)v9434;
const BV v9435=bt("concurrency"); (void)v9435;
const BV v9436=f_requireEffect(v9434, v9435); (void)v9436;
const BV v9437=bt("Unit"); (void)v9437;
return v9437;
return bi(0);}
BV f_registerList(BV x_c, BV x_index, BV x_prefix, BV x_duplicate){
(void)x_c;
(void)x_index;
(void)x_prefix;
(void)x_duplicate;
const BV v9438=x_c; (void)v9438;
const BV v9439=x_c; (void)v9439;
const BV v9440=b_num("1"); (void)v9440;
const BV v9441=x_index; (void)v9441;
const BV v9442=f_child(v9439, v9440, v9441); (void)v9442;
const BV v9443=b_num("0"); (void)v9443;
const BV v9444=f_child(v9438, v9442, v9443); (void)v9444;
BV x_item=v9444; (void)x_item;
for(;;){
const BV v9445=x_item; (void)v9445;
const BV v9446=b_num("0"); (void)v9446;
const BV v9447=bb(b_cmp(v9445,v9446)!=0); (void)v9447;
if(!v9447.i)break;
const BV v9448=x_prefix; (void)v9448;
const BV v9449=x_c; (void)v9449;
const BV v9450=x_item; (void)v9450;
const BV v9451=b_num("1"); (void)v9451;
const BV v9452=f_atom(v9449, v9450, v9451); (void)v9452;
const BV v9453=b_concat(v9448,v9452); (void)v9453;
BV x_key=v9453; (void)x_key;
const BV v9454=x_c; (void)v9454;
const BV v9455=x_key; (void)v9455;
const BV v9456=f_number(v9454, v9455); (void)v9456;
const BV v9457=b_num("0"); (void)v9457;
const BV v9458=bb(b_cmp(v9456,v9457)!=0); (void)v9458;
BV v9459=v9458;
if(v9458.i){
const BV v9460=x_duplicate; (void)v9460;
const BV v9461=bt(""); (void)v9461;
const BV v9462=bb(b_cmp(v9460,v9461)!=0); (void)v9462;
v9459=v9462;}
const BV v9463=v9459; (void)v9463;
if(v9463.i){
const BV v9464=x_c; (void)v9464;
const BV v9465=x_duplicate; (void)v9465;
const BV v9466=f_pendingError(v9464, v9465); (void)v9466;
}
const BV v9467=x_c; (void)v9467;
const BV v9468=x_key; (void)v9468;
const BV v9469=x_item; (void)v9469;
const BV v9470=f_mark(v9467, v9468, v9469); (void)v9470;
const BV v9471=x_c; (void)v9471;
const BV v9472=x_item; (void)v9472;
const BV v9473=f_sibling(v9471, v9472); (void)v9473;
x_item=v9473;
}
return bi(0);}
BV f_checkImpl(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v9474=x_c; (void)v9474;
const BV v9475=x_c; (void)v9475;
const BV v9476=x_n; (void)v9476;
const BV v9477=b_num("2"); (void)v9477;
const BV v9478=f_child(v9475, v9476, v9477); (void)v9478;
const BV v9479=b_num("1"); (void)v9479;
const BV v9480=f_atom(v9474, v9478, v9479); (void)v9480;
BV x_owner=v9480; (void)x_owner;
const BV v9481=x_c; (void)v9481;
const BV v9482=x_n; (void)v9482;
const BV v9483=b_num("1"); (void)v9483;
const BV v9484=f_atom(v9481, v9482, v9483); (void)v9484;
BV x_iface=v9484; (void)x_iface;
const BV v9485=x_c; (void)v9485;
const BV v9486=x_n; (void)v9486;
const BV v9487=b_num("3"); (void)v9487;
const BV v9488=f_child(v9485, v9486, v9487); (void)v9488;
BV x_methods=v9488; (void)x_methods;
const BV v9489=x_c; (void)v9489;
const BV v9490=bt("interface:"); (void)v9490;
const BV v9491=x_iface; (void)v9491;
const BV v9492=b_concat(v9490,v9491); (void)v9492;
const BV v9493=f_number(v9489, v9492); (void)v9493;
BV x_decl=v9493; (void)x_decl;
const BV v9494=x_c; (void)v9494;
const BV v9495=x_decl; (void)v9495;
const BV v9496=b_num("2"); (void)v9496;
const BV v9497=f_child(v9494, v9495, v9496); (void)v9497;
BV x_prototypes=v9497; (void)x_prototypes;
const BV v9498=x_c; (void)v9498;
const BV v9499=bt("impl:"); (void)v9499;
const BV v9500=x_owner; (void)v9500;
const BV v9501=b_concat(v9499,v9500); (void)v9501;
const BV v9502=bt(":"); (void)v9502;
const BV v9503=b_concat(v9501,v9502); (void)v9503;
const BV v9504=x_iface; (void)v9504;
const BV v9505=b_concat(v9503,v9504); (void)v9505;
const BV v9506=x_n; (void)v9506;
const BV v9507=f_mark(v9498, v9505, v9506); (void)v9507;
const BV v9508=x_c; (void)v9508;
const BV v9509=x_methods; (void)v9509;
const BV v9510=b_num("0"); (void)v9510;
const BV v9511=f_child(v9508, v9509, v9510); (void)v9511;
BV x_m=v9511; (void)x_m;
for(;;){
const BV v9512=x_m; (void)v9512;
const BV v9513=b_num("0"); (void)v9513;
const BV v9514=bb(b_cmp(v9512,v9513)!=0); (void)v9514;
if(!v9514.i)break;
const BV v9515=x_c; (void)v9515;
const BV v9516=x_m; (void)v9516;
const BV v9517=b_num("1"); (void)v9517;
const BV v9518=f_atom(v9515, v9516, v9517); (void)v9518;
BV x_name=v9518; (void)x_name;
const BV v9519=bt("method:"); (void)v9519;
const BV v9520=x_owner; (void)v9520;
const BV v9521=b_concat(v9519,v9520); (void)v9521;
const BV v9522=bt("."); (void)v9522;
const BV v9523=b_concat(v9521,v9522); (void)v9523;
const BV v9524=x_name; (void)v9524;
const BV v9525=b_concat(v9523,v9524); (void)v9525;
BV x_key=v9525; (void)x_key;
const BV v9526=x_c; (void)v9526;
const BV v9527=x_key; (void)v9527;
const BV v9528=f_number(v9526, v9527); (void)v9528;
const BV v9529=b_num("0"); (void)v9529;
const BV v9530=bb(b_cmp(v9528,v9529)!=0); (void)v9530;
if(v9530.i){
const BV v9531=x_c; (void)v9531;
const BV v9532=bt("duplicate method implementation"); (void)v9532;
const BV v9533=f_pendingError(v9531, v9532); (void)v9533;
}
const BV v9534=x_c; (void)v9534;
const BV v9535=x_key; (void)v9535;
const BV v9536=x_m; (void)v9536;
const BV v9537=f_mark(v9534, v9535, v9536); (void)v9537;
const BV v9538=x_c; (void)v9538;
const BV v9539=bt("pureMethod:"); (void)v9539;
const BV v9540=x_name; (void)v9540;
const BV v9541=b_concat(v9539,v9540); (void)v9541;
const BV v9542=x_m; (void)v9542;
const BV v9543=f_mark(v9538, v9541, v9542); (void)v9543;
const BV v9544=x_c; (void)v9544;
const BV v9545=x_m; (void)v9545;
const BV v9546=f_sibling(v9544, v9545); (void)v9546;
x_m=v9546;
}
const BV v9547=x_iface; (void)v9547;
const BV v9548=bt("~"); (void)v9548;
const BV v9549=bb(b_cmp(v9547,v9548)==0); (void)v9549;
if(v9549.i){
return bi(0);
}
const BV v9550=x_decl; (void)v9550;
const BV v9551=b_num("0"); (void)v9551;
const BV v9552=bb(b_cmp(v9550,v9551)==0); (void)v9552;
if(v9552.i){
const BV v9553=x_c; (void)v9553;
const BV v9554=bt("unknown interface "); (void)v9554;
const BV v9555=x_iface; (void)v9555;
const BV v9556=b_concat(v9554,v9555); (void)v9556;
const BV v9557=f_pendingError(v9553, v9556); (void)v9557;
return bi(0);
}
const BV v9559=b_num("0"); (void)v9559;
const BV v9560=b_num("2"); (void)v9560;
for(int v9558=v9559.i;v9558<v9560.i;v9558++){
BV x_side=bi(v9558); (void)x_side;
const BV v9561=x_prototypes; (void)v9561;
BV x_items=v9561; (void)x_items;
const BV v9562=x_methods; (void)v9562;
BV x_other=v9562; (void)x_other;
const BV v9563=x_side; (void)v9563;
const BV v9564=b_num("1"); (void)v9564;
const BV v9565=bb(b_cmp(v9563,v9564)==0); (void)v9565;
if(v9565.i){
const BV v9566=x_methods; (void)v9566;
x_items=v9566;
const BV v9567=x_prototypes; (void)v9567;
x_other=v9567;
}
const BV v9568=x_c; (void)v9568;
const BV v9569=x_items; (void)v9569;
const BV v9570=b_num("1"); (void)v9570;
const BV v9571=x_other; (void)v9571;
const BV v9572=b_num("1"); (void)v9572;
const BV v9573=f_unmatchedNames(v9568, v9569, v9570, v9571, v9572); (void)v9573;
BV x_absent=v9573; (void)x_absent;
const BV v9574=x_absent; (void)v9574;
const BV v9575=bt(""); (void)v9575;
const BV v9576=bb(b_cmp(v9574,v9575)!=0); (void)v9576;
if(v9576.i){
const BV v9577=x_side; (void)v9577;
const BV v9578=b_num("0"); (void)v9578;
const BV v9579=bb(b_cmp(v9577,v9578)==0); (void)v9579;
if(v9579.i){
const BV v9580=x_c; (void)v9580;
const BV v9581=bt("impl "); (void)v9581;
const BV v9582=x_iface; (void)v9582;
const BV v9583=b_concat(v9581,v9582); (void)v9583;
const BV v9584=bt(" for "); (void)v9584;
const BV v9585=b_concat(v9583,v9584); (void)v9585;
const BV v9586=x_owner; (void)v9586;
const BV v9587=b_concat(v9585,v9586); (void)v9587;
const BV v9588=bt(" misses ["); (void)v9588;
const BV v9589=b_concat(v9587,v9588); (void)v9589;
const BV v9590=x_absent; (void)v9590;
const BV v9591=b_concat(v9589,v9590); (void)v9591;
const BV v9592=bt("]"); (void)v9592;
const BV v9593=b_concat(v9591,v9592); (void)v9593;
const BV v9594=f_pendingError(v9580, v9593); (void)v9594;
}else{
const BV v9595=x_c; (void)v9595;
const BV v9596=bt("impl has methods not in "); (void)v9596;
const BV v9597=x_iface; (void)v9597;
const BV v9598=b_concat(v9596,v9597); (void)v9598;
const BV v9599=bt(": ["); (void)v9599;
const BV v9600=b_concat(v9598,v9599); (void)v9600;
const BV v9601=x_absent; (void)v9601;
const BV v9602=b_concat(v9600,v9601); (void)v9602;
const BV v9603=bt("]"); (void)v9603;
const BV v9604=b_concat(v9602,v9603); (void)v9604;
const BV v9605=f_pendingError(v9595, v9604); (void)v9605;
}
}
}
const BV v9606=x_c; (void)v9606;
const BV v9607=x_methods; (void)v9607;
const BV v9608=b_num("0"); (void)v9608;
const BV v9609=f_child(v9606, v9607, v9608); (void)v9609;
x_m=v9609;
for(;;){
const BV v9610=x_m; (void)v9610;
const BV v9611=b_num("0"); (void)v9611;
const BV v9612=bb(b_cmp(v9610,v9611)!=0); (void)v9612;
if(!v9612.i)break;
const BV v9613=x_c; (void)v9613;
const BV v9614=x_m; (void)v9614;
const BV v9615=b_num("1"); (void)v9615;
const BV v9616=f_atom(v9613, v9614, v9615); (void)v9616;
BV x_name=v9616; (void)x_name;
const BV v9617=x_c; (void)v9617;
const BV v9618=x_prototypes; (void)v9618;
const BV v9619=x_name; (void)v9619;
const BV v9620=f_findItem(v9617, v9618, v9619); (void)v9620;
BV x_proto=v9620; (void)x_proto;
const BV v9621=x_c; (void)v9621;
const BV v9622=x_proto; (void)v9622;
const BV v9623=b_num("2"); (void)v9623;
const BV v9624=f_child(v9621, v9622, v9623); (void)v9624;
BV x_left=v9624; (void)x_left;
const BV v9625=x_c; (void)v9625;
const BV v9626=x_m; (void)v9626;
const BV v9627=b_num("2"); (void)v9627;
const BV v9628=f_child(v9625, v9626, v9627); (void)v9628;
BV x_right=v9628; (void)x_right;
const BV v9629=x_c; (void)v9629;
const BV v9630=x_left; (void)v9630;
const BV v9631=f_arity(v9629, v9630); (void)v9631;
const BV v9632=x_c; (void)v9632;
const BV v9633=x_right; (void)v9633;
const BV v9634=f_arity(v9632, v9633); (void)v9634;
const BV v9635=bb(b_cmp(v9631,v9634)!=0); (void)v9635;
if(v9635.i){
const BV v9636=x_c; (void)v9636;
const BV v9637=bt("method signature mismatch for "); (void)v9637;
const BV v9638=x_name; (void)v9638;
const BV v9639=b_concat(v9637,v9638); (void)v9639;
const BV v9640=f_pendingError(v9636, v9639); (void)v9640;
}
const BV v9642=b_num("0"); (void)v9642;
const BV v9643=x_c; (void)v9643;
const BV v9644=x_left; (void)v9644;
const BV v9645=f_arity(v9643, v9644); (void)v9645;
for(int v9641=v9642.i;v9641<v9645.i;v9641++){
BV x_i=bi(v9641); (void)x_i;
const BV v9646=x_c; (void)v9646;
const BV v9647=x_c; (void)v9647;
const BV v9648=x_left; (void)v9648;
const BV v9649=x_i; (void)v9649;
const BV v9650=f_child(v9647, v9648, v9649); (void)v9650;
const BV v9651=b_num("2"); (void)v9651;
const BV v9652=f_typeAt(v9646, v9650, v9651); (void)v9652;
const BV v9653=x_c; (void)v9653;
const BV v9654=x_c; (void)v9654;
const BV v9655=x_right; (void)v9655;
const BV v9656=x_i; (void)v9656;
const BV v9657=f_child(v9654, v9655, v9656); (void)v9657;
const BV v9658=b_num("2"); (void)v9658;
const BV v9659=f_typeAt(v9653, v9657, v9658); (void)v9659;
const BV v9660=bb(b_cmp(v9652,v9659)!=0); (void)v9660;
if(v9660.i){
const BV v9661=x_c; (void)v9661;
const BV v9662=bt("method parameter mismatch for "); (void)v9662;
const BV v9663=x_name; (void)v9663;
const BV v9664=b_concat(v9662,v9663); (void)v9664;
const BV v9665=f_pendingError(v9661, v9664); (void)v9665;
}
}
const BV v9666=x_c; (void)v9666;
const BV v9667=x_proto; (void)v9667;
const BV v9668=b_num("3"); (void)v9668;
const BV v9669=f_typeAt(v9666, v9667, v9668); (void)v9669;
const BV v9670=x_c; (void)v9670;
const BV v9671=x_m; (void)v9671;
const BV v9672=b_num("3"); (void)v9672;
const BV v9673=f_typeAt(v9670, v9671, v9672); (void)v9673;
const BV v9674=bb(b_cmp(v9669,v9673)!=0); (void)v9674;
if(v9674.i){
const BV v9675=x_c; (void)v9675;
const BV v9676=bt("method return type mismatch for "); (void)v9676;
const BV v9677=x_name; (void)v9677;
const BV v9678=b_concat(v9676,v9677); (void)v9678;
const BV v9679=f_pendingError(v9675, v9678); (void)v9679;
}
const BV v9680=x_c; (void)v9680;
const BV v9681=x_m; (void)v9681;
const BV v9682=f_sibling(v9680, v9681); (void)v9682;
x_m=v9682;
}
return bi(0);}
BV f_checkBody(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v9683=x_c; (void)v9683;
const BV v9684=x_n; (void)v9684;
const BV v9685=f_enter(v9683, v9684); (void)v9685;
BV x_inner=v9685; (void)x_inner;
const BV v9686=x_c; (void)v9686;
const BV v9687=x_n; (void)v9687;
const BV v9688=b_num("4"); (void)v9688;
const BV v9689=f_child(v9686, v9687, v9688); (void)v9689;
BV x_body=v9689; (void)x_body;
const BV v9690=x_c; (void)v9690;
const BV v9691=x_n; (void)v9691;
const BV v9692=b_num("6"); (void)v9692;
const BV v9693=f_child(v9690, v9691, v9692); (void)v9693;
x_inner=b_with(x_inner,6,v9693);
const BV v9694=x_c; (void)v9694;
const BV v9695=x_n; (void)v9695;
const BV v9696=f_tag(v9694, v9695); (void)v9696;
const BV v9697=bt("StageDecl"); (void)v9697;
const BV v9698=bb(b_cmp(v9696,v9697)==0); (void)v9698;
if(v9698.i){
const BV v9699=x_c; (void)v9699;
const BV v9700=x_n; (void)v9700;
const BV v9701=b_num("5"); (void)v9701;
const BV v9702=f_child(v9699, v9700, v9701); (void)v9702;
x_body=v9702;
const BV v9703=x_c; (void)v9703;
const BV v9704=x_n; (void)v9704;
const BV v9705=b_num("4"); (void)v9705;
const BV v9706=f_child(v9703, v9704, v9705); (void)v9706;
x_inner=b_with(x_inner,6,v9706);
}else{
const BV v9707=x_c; (void)v9707;
const BV v9708=x_n; (void)v9708;
const BV v9709=b_num("3"); (void)v9709;
const BV v9710=f_typeAt(v9707, v9708, v9709); (void)v9710;
x_inner=b_with(x_inner,5,v9710);
const BV v9711=x_c; (void)v9711;
const BV v9712=x_n; (void)v9712;
const BV v9713=b_num("8"); (void)v9713;
const BV v9714=f_atom(v9711, v9712, v9713); (void)v9714;
const BV v9715=bt("true"); (void)v9715;
const BV v9716=bb(b_cmp(v9714,v9715)==0); (void)v9716;
x_inner=b_with(x_inner,8,v9716);
const BV v9717=x_c; (void)v9717;
const BV v9718=x_c; (void)v9718;
const BV v9719=x_n; (void)v9719;
const BV v9720=b_num("7"); (void)v9720;
const BV v9721=f_child(v9718, v9719, v9720); (void)v9721;
const BV v9722=b_num("0"); (void)v9722;
const BV v9723=f_child(v9717, v9721, v9722); (void)v9723;
BV x_pair=v9723; (void)x_pair;
for(;;){
const BV v9724=x_pair; (void)v9724;
const BV v9725=b_num("0"); (void)v9725;
const BV v9726=bb(b_cmp(v9724,v9725)!=0); (void)v9726;
if(!v9726.i)break;
const BV v9727=x_c; (void)v9727;
const BV v9728=x_c; (void)v9728;
const BV v9729=x_n; (void)v9729;
const BV v9730=b_num("5"); (void)v9730;
const BV v9731=f_child(v9728, v9729, v9730); (void)v9731;
const BV v9732=x_c; (void)v9732;
const BV v9733=x_pair; (void)v9733;
const BV v9734=f_tag(v9732, v9733); (void)v9734;
const BV v9735=f_position(v9727, v9731, v9734); (void)v9735;
const BV v9736=b_num("0"); (void)v9736;
const BV v9737=bb(b_cmp(v9735,v9736)<0); (void)v9737;
if(v9737.i){
const BV v9738=x_c; (void)v9738;
const BV v9739=bt("constraint uses unknown generic parameter "); (void)v9739;
const BV v9740=x_c; (void)v9740;
const BV v9741=x_pair; (void)v9741;
const BV v9742=f_tag(v9740, v9741); (void)v9742;
const BV v9743=b_concat(v9739,v9742); (void)v9743;
const BV v9744=f_pendingError(v9738, v9743); (void)v9744;
}
const BV v9745=x_c; (void)v9745;
const BV v9746=x_pair; (void)v9746;
const BV v9747=b_num("1"); (void)v9747;
const BV v9748=f_atom(v9745, v9746, v9747); (void)v9748;
BV x_iface=v9748; (void)x_iface;
const BV v9749=x_c; (void)v9749;
const BV v9750=bt("interface:"); (void)v9750;
const BV v9751=x_iface; (void)v9751;
const BV v9752=b_concat(v9750,v9751); (void)v9752;
const BV v9753=f_number(v9749, v9752); (void)v9753;
const BV v9754=b_num("0"); (void)v9754;
const BV v9755=bb(b_cmp(v9753,v9754)==0); (void)v9755;
if(v9755.i){
const BV v9756=x_c; (void)v9756;
const BV v9757=bt("constraint uses unknown interface "); (void)v9757;
const BV v9758=x_iface; (void)v9758;
const BV v9759=b_concat(v9757,v9758); (void)v9759;
const BV v9760=f_pendingError(v9756, v9759); (void)v9760;
}
const BV v9761=x_c; (void)v9761;
const BV v9762=x_pair; (void)v9762;
const BV v9763=f_sibling(v9761, v9762); (void)v9763;
x_pair=v9763;
}
}
const BV v9764=x_c; (void)v9764;
const BV v9765=x_n; (void)v9765;
const BV v9766=x_c; (void)v9766;
const BV v9767=x_n; (void)v9767;
const BV v9768=f_arity(v9766, v9767); (void)v9768;
const BV v9769=b_num("1"); (void)v9769;
const BV v9770=bi((int32_t)((uint32_t)v9768.i-(uint32_t)v9769.i)); (void)v9770;
const BV v9771=f_atom(v9764, v9765, v9770); (void)v9771;
const BV v9772=bt("true"); (void)v9772;
const BV v9773=bb(b_cmp(v9771,v9772)!=0); (void)v9773;
if(v9773.i){
const BV v9774=b_num("0"); (void)v9774;
x_inner=b_with(x_inner,6,v9774);
}
const BV v9775=x_c; (void)v9775;
const BV v9776=bt("owner"); (void)v9776;
const BV v9777=x_n; (void)v9777;
const BV v9778=f_mark(v9775, v9776, v9777); (void)v9778;
const BV v9779=x_c; (void)v9779;
const BV v9780=bt("contract:"); (void)v9780;
const BV v9781=x_n; (void)v9781;
const BV v9782=b_int_to_text(v9781); (void)v9782;
const BV v9783=b_concat(v9780,v9782); (void)v9783;
const BV v9784=x_inner; (void)v9784;
const BV v9785=b_field(v9784,6); (void)v9785;
const BV v9786=f_mark(v9779, v9783, v9785); (void)v9786;
const BV v9787=x_c; (void)v9787;
const BV v9788=x_c; (void)v9788;
const BV v9789=x_n; (void)v9789;
const BV v9790=b_num("2"); (void)v9790;
const BV v9791=f_child(v9788, v9789, v9790); (void)v9791;
const BV v9792=b_num("0"); (void)v9792;
const BV v9793=f_child(v9787, v9791, v9792); (void)v9793;
BV x_param=v9793; (void)x_param;
for(;;){
const BV v9794=x_param; (void)v9794;
const BV v9795=b_num("0"); (void)v9795;
const BV v9796=bb(b_cmp(v9794,v9795)!=0); (void)v9796;
if(!v9796.i)break;
const BV v9797=x_inner; (void)v9797;
const BV v9798=x_c; (void)v9798;
const BV v9799=x_param; (void)v9799;
const BV v9800=b_num("1"); (void)v9800;
const BV v9801=f_atom(v9798, v9799, v9800); (void)v9801;
const BV v9802=x_c; (void)v9802;
const BV v9803=x_param; (void)v9803;
const BV v9804=b_num("2"); (void)v9804;
const BV v9805=f_typeAt(v9802, v9803, v9804); (void)v9805;
const BV v9806=bb(0); (void)v9806;
const BV v9807=f_bind(v9797, v9801, v9805, v9806); (void)v9807;
const BV v9808=x_c; (void)v9808;
const BV v9809=x_param; (void)v9809;
const BV v9810=f_sibling(v9808, v9809); (void)v9810;
x_param=v9810;
}
const BV v9811=x_inner; (void)v9811;
const BV v9812=x_body; (void)v9812;
const BV v9813=f_checkBlock(v9811, v9812); (void)v9813;
return bi(0);}
BV f_checkTree(BV x_c){
(void)x_c;
const BV v9814=x_c; (void)v9814;
const BV v9815=b_num("1"); (void)v9815;
const BV v9816=bt("fn:"); (void)v9816;
const BV v9817=bt(""); (void)v9817;
const BV v9818=f_registerList(v9814, v9815, v9816, v9817); (void)v9818;
const BV v9819=x_c; (void)v9819;
const BV v9820=x_c; (void)v9820;
const BV v9821=b_num("1"); (void)v9821;
const BV v9822=b_num("12"); (void)v9822;
const BV v9823=f_child(v9820, v9821, v9822); (void)v9823;
const BV v9824=b_num("0"); (void)v9824;
const BV v9825=f_child(v9819, v9823, v9824); (void)v9825;
BV x_n=v9825; (void)x_n;
for(;;){
const BV v9826=x_n; (void)v9826;
const BV v9827=b_num("0"); (void)v9827;
const BV v9828=bb(b_cmp(v9826,v9827)!=0); (void)v9828;
if(!v9828.i)break;
const BV v9829=x_c; (void)v9829;
const BV v9830=x_n; (void)v9830;
const BV v9831=b_num("2"); (void)v9831;
const BV v9832=f_atom(v9829, v9830, v9831); (void)v9832;
BV x_alias=v9832; (void)x_alias;
const BV v9833=x_c; (void)v9833;
const BV v9834=bt("fn:"); (void)v9834;
const BV v9835=x_alias; (void)v9835;
const BV v9836=b_concat(v9834,v9835); (void)v9836;
const BV v9837=f_number(v9833, v9836); (void)v9837;
const BV v9838=b_num("0"); (void)v9838;
const BV v9839=bb(b_cmp(v9837,v9838)!=0); (void)v9839;
if(v9839.i){
const BV v9840=x_c; (void)v9840;
const BV v9841=bt("Python import alias "); (void)v9841;
const BV v9842=x_alias; (void)v9842;
const BV v9843=b_concat(v9841,v9842); (void)v9843;
const BV v9844=bt(" conflicts with function name"); (void)v9844;
const BV v9845=b_concat(v9843,v9844); (void)v9845;
const BV v9846=f_pendingError(v9840, v9845); (void)v9846;
}
const BV v9847=x_c; (void)v9847;
const BV v9848=bt("py:"); (void)v9848;
const BV v9849=x_alias; (void)v9849;
const BV v9850=b_concat(v9848,v9849); (void)v9850;
const BV v9851=f_number(v9847, v9850); (void)v9851;
const BV v9852=b_num("0"); (void)v9852;
const BV v9853=bb(b_cmp(v9851,v9852)!=0); (void)v9853;
if(v9853.i){
const BV v9854=x_c; (void)v9854;
const BV v9855=bt("duplicate Python import alias"); (void)v9855;
const BV v9856=f_pendingError(v9854, v9855); (void)v9856;
}
const BV v9857=x_c; (void)v9857;
const BV v9858=bt("py:"); (void)v9858;
const BV v9859=x_alias; (void)v9859;
const BV v9860=b_concat(v9858,v9859); (void)v9860;
const BV v9861=x_n; (void)v9861;
const BV v9862=f_mark(v9857, v9860, v9861); (void)v9862;
const BV v9863=x_c; (void)v9863;
const BV v9864=bt("py:"); (void)v9864;
const BV v9865=x_alias; (void)v9865;
const BV v9866=b_concat(v9864,v9865); (void)v9866;
const BV v9867=bt("PyValue"); (void)v9867;
const BV v9868=f_save(v9863, v9866, v9867); (void)v9868;
const BV v9869=x_c; (void)v9869;
const BV v9870=x_n; (void)v9870;
const BV v9871=f_sibling(v9869, v9870); (void)v9871;
x_n=v9871;
}
const BV v9872=x_c; (void)v9872;
const BV v9873=bt("fn:main"); (void)v9873;
const BV v9874=f_number(v9872, v9873); (void)v9874;
const BV v9875=b_num("0"); (void)v9875;
const BV v9876=bb(b_cmp(v9874,v9875)==0); (void)v9876;
if(v9876.i){
const BV v9877=x_c; (void)v9877;
const BV v9878=bt("program must define fn main()"); (void)v9878;
const BV v9879=f_pendingError(v9877, v9878); (void)v9879;
}
const BV v9880=x_c; (void)v9880;
const BV v9881=b_num("2"); (void)v9881;
const BV v9882=bt("record:"); (void)v9882;
const BV v9883=bt("duplicate record declaration"); (void)v9883;
const BV v9884=f_registerList(v9880, v9881, v9882, v9883); (void)v9884;
const BV v9885=x_c; (void)v9885;
const BV v9886=b_num("3"); (void)v9886;
const BV v9887=bt("enum:"); (void)v9887;
const BV v9888=bt("duplicate enum declaration"); (void)v9888;
const BV v9889=f_registerList(v9885, v9886, v9887, v9888); (void)v9889;
const BV v9890=x_c; (void)v9890;
const BV v9891=b_num("6"); (void)v9891;
const BV v9892=bt("alias:"); (void)v9892;
const BV v9893=bt("duplicate type alias"); (void)v9893;
const BV v9894=f_registerList(v9890, v9891, v9892, v9893); (void)v9894;
const BV v9895=x_c; (void)v9895;
const BV v9896=b_num("7"); (void)v9896;
const BV v9897=bt("interface:"); (void)v9897;
const BV v9898=bt("duplicate interface declaration"); (void)v9898;
const BV v9899=f_registerList(v9895, v9896, v9897, v9898); (void)v9899;
const BV v9900=x_c; (void)v9900;
const BV v9901=b_num("9"); (void)v9901;
const BV v9902=bt("stage:"); (void)v9902;
const BV v9903=bt("duplicate stage declaration"); (void)v9903;
const BV v9904=f_registerList(v9900, v9901, v9902, v9903); (void)v9904;
const BV v9905=x_c; (void)v9905;
const BV v9906=b_num("10"); (void)v9906;
const BV v9907=bt("pipeline:"); (void)v9907;
const BV v9908=bt("duplicate pipeline declaration"); (void)v9908;
const BV v9909=f_registerList(v9905, v9906, v9907, v9908); (void)v9909;
const BV v9911=b_num("8"); (void)v9911;
const BV v9912=b_num("11"); (void)v9912;
for(int v9910=v9911.i;v9910<v9912.i;v9910++){
BV x_index=bi(v9910); (void)x_index;
const BV v9913=x_c; (void)v9913;
const BV v9914=x_c; (void)v9914;
const BV v9915=b_num("1"); (void)v9915;
const BV v9916=x_index; (void)v9916;
const BV v9917=f_child(v9914, v9915, v9916); (void)v9917;
const BV v9918=b_num("0"); (void)v9918;
const BV v9919=f_child(v9913, v9917, v9918); (void)v9919;
x_n=v9919;
for(;;){
const BV v9920=x_n; (void)v9920;
const BV v9921=b_num("0"); (void)v9921;
const BV v9922=bb(b_cmp(v9920,v9921)!=0); (void)v9922;
if(!v9922.i)break;
const BV v9923=x_index; (void)v9923;
const BV v9924=b_num("8"); (void)v9924;
const BV v9925=bb(b_cmp(v9923,v9924)==0); (void)v9925;
if(v9925.i){
const BV v9926=x_c; (void)v9926;
const BV v9927=x_n; (void)v9927;
const BV v9928=f_checkImpl(v9926, v9927); (void)v9928;
}
const BV v9929=x_index; (void)v9929;
const BV v9930=b_num("9"); (void)v9930;
const BV v9931=bb(b_cmp(v9929,v9930)==0); (void)v9931;
BV v9932=v9931;
if(v9931.i){
const BV v9933=x_c; (void)v9933;
const BV v9934=x_n; (void)v9934;
const BV v9935=b_num("3"); (void)v9935;
const BV v9936=f_atom(v9933, v9934, v9935); (void)v9936;
const BV v9937=bt("0"); (void)v9937;
const BV v9938=bb(b_cmp(v9936,v9937)==0); (void)v9938;
v9932=v9938;}
const BV v9939=v9932; (void)v9939;
if(v9939.i){
const BV v9940=x_c; (void)v9940;
const BV v9941=bt("stage "); (void)v9941;
const BV v9942=x_c; (void)v9942;
const BV v9943=x_n; (void)v9943;
const BV v9944=b_num("1"); (void)v9944;
const BV v9945=f_atom(v9942, v9943, v9944); (void)v9945;
const BV v9946=b_concat(v9941,v9945); (void)v9946;
const BV v9947=bt(" capacity must be positive"); (void)v9947;
const BV v9948=b_concat(v9946,v9947); (void)v9948;
const BV v9949=f_pendingError(v9940, v9948); (void)v9949;
}
const BV v9950=x_index; (void)v9950;
const BV v9951=b_num("10"); (void)v9951;
const BV v9952=bb(b_cmp(v9950,v9951)==0); (void)v9952;
if(v9952.i){
const BV v9953=x_c; (void)v9953;
const BV v9954=x_n; (void)v9954;
const BV v9955=f_checkEdges(v9953, v9954); (void)v9955;
}
const BV v9956=x_c; (void)v9956;
const BV v9957=x_n; (void)v9957;
const BV v9958=f_sibling(v9956, v9957); (void)v9958;
x_n=v9958;
}
}
const BV v9960=b_num("2"); (void)v9960;
const BV v9961=b_num("4"); (void)v9961;
for(int v9959=v9960.i;v9959<v9961.i;v9959++){
BV x_index=bi(v9959); (void)x_index;
const BV v9962=x_c; (void)v9962;
const BV v9963=x_c; (void)v9963;
const BV v9964=b_num("1"); (void)v9964;
const BV v9965=x_index; (void)v9965;
const BV v9966=f_child(v9963, v9964, v9965); (void)v9966;
const BV v9967=b_num("0"); (void)v9967;
const BV v9968=f_child(v9962, v9966, v9967); (void)v9968;
x_n=v9968;
for(;;){
const BV v9969=x_n; (void)v9969;
const BV v9970=b_num("0"); (void)v9970;
const BV v9971=bb(b_cmp(v9969,v9970)!=0); (void)v9971;
if(!v9971.i)break;
const BV v9972=x_c; (void)v9972;
const BV v9973=x_n; (void)v9973;
const BV v9974=b_num("2"); (void)v9974;
const BV v9975=f_child(v9972, v9973, v9974); (void)v9975;
BV x_items=v9975; (void)x_items;
const BV v9976=x_c; (void)v9976;
const BV v9977=x_items; (void)v9977;
const BV v9978=b_num("0"); (void)v9978;
const BV v9979=f_child(v9976, v9977, v9978); (void)v9979;
BV x_item=v9979; (void)x_item;
for(;;){
const BV v9980=x_item; (void)v9980;
const BV v9981=b_num("0"); (void)v9981;
const BV v9982=bb(b_cmp(v9980,v9981)!=0); (void)v9982;
if(!v9982.i)break;
const BV v9983=x_c; (void)v9983;
const BV v9984=x_items; (void)v9984;
const BV v9985=x_c; (void)v9985;
const BV v9986=x_item; (void)v9986;
const BV v9987=b_num("1"); (void)v9987;
const BV v9988=f_atom(v9985, v9986, v9987); (void)v9988;
const BV v9989=f_findItem(v9983, v9984, v9988); (void)v9989;
const BV v9990=x_item; (void)v9990;
const BV v9991=bb(b_cmp(v9989,v9990)!=0); (void)v9991;
if(v9991.i){
const BV v9992=x_index; (void)v9992;
const BV v9993=b_num("2"); (void)v9993;
const BV v9994=bb(b_cmp(v9992,v9993)==0); (void)v9994;
if(v9994.i){
const BV v9995=x_c; (void)v9995;
const BV v9996=bt("duplicate field in record "); (void)v9996;
const BV v9997=x_c; (void)v9997;
const BV v9998=x_n; (void)v9998;
const BV v9999=b_num("1"); (void)v9999;
const BV v10000=f_atom(v9997, v9998, v9999); (void)v10000;
const BV v10001=b_concat(v9996,v10000); (void)v10001;
const BV v10002=f_pendingError(v9995, v10001); (void)v10002;
}else{
const BV v10003=x_c; (void)v10003;
const BV v10004=bt("duplicate variant in enum "); (void)v10004;
const BV v10005=x_c; (void)v10005;
const BV v10006=x_n; (void)v10006;
const BV v10007=b_num("1"); (void)v10007;
const BV v10008=f_atom(v10005, v10006, v10007); (void)v10008;
const BV v10009=b_concat(v10004,v10008); (void)v10009;
const BV v10010=f_pendingError(v10003, v10009); (void)v10010;
}
}
const BV v10011=x_c; (void)v10011;
const BV v10012=x_item; (void)v10012;
const BV v10013=f_sibling(v10011, v10012); (void)v10013;
x_item=v10013;
}
const BV v10014=x_c; (void)v10014;
const BV v10015=x_n; (void)v10015;
const BV v10016=f_sibling(v10014, v10015); (void)v10016;
x_n=v10016;
}
}
const BV v10017=x_c; (void)v10017;
const BV v10018=x_c; (void)v10018;
const BV v10019=b_num("1"); (void)v10019;
const BV v10020=b_num("11"); (void)v10020;
const BV v10021=f_child(v10018, v10019, v10020); (void)v10021;
const BV v10022=b_num("0"); (void)v10022;
const BV v10023=f_child(v10017, v10021, v10022); (void)v10023;
x_n=v10023;
for(;;){
const BV v10024=x_n; (void)v10024;
const BV v10025=b_num("0"); (void)v10025;
const BV v10026=bb(b_cmp(v10024,v10025)!=0); (void)v10026;
if(!v10026.i)break;
const BV v10027=x_c; (void)v10027;
const BV v10028=x_n; (void)v10028;
const BV v10029=b_num("1"); (void)v10029;
const BV v10030=f_atom(v10027, v10028, v10029); (void)v10030;
BV x_name=v10030; (void)x_name;
const BV v10031=x_c; (void)v10031;
const BV v10032=bt("fn:"); (void)v10032;
const BV v10033=x_name; (void)v10033;
const BV v10034=b_concat(v10032,v10033); (void)v10034;
const BV v10035=f_number(v10031, v10034); (void)v10035;
BV x_previous=v10035; (void)x_previous;
const BV v10036=x_c; (void)v10036;
const BV v10037=x_previous; (void)v10037;
const BV v10038=f_tag(v10036, v10037); (void)v10038;
const BV v10039=bt("ExternDecl"); (void)v10039;
const BV v10040=bb(b_cmp(v10038,v10039)==0); (void)v10040;
if(v10040.i){
const BV v10041=x_c; (void)v10041;
const BV v10042=bt("duplicate extern declaration"); (void)v10042;
const BV v10043=f_pendingError(v10041, v10042); (void)v10043;
}else{
const BV v10044=x_previous; (void)v10044;
const BV v10045=b_num("0"); (void)v10045;
const BV v10046=bb(b_cmp(v10044,v10045)!=0); (void)v10046;
if(v10046.i){
const BV v10047=x_c; (void)v10047;
const BV v10048=bt("extern "); (void)v10048;
const BV v10049=x_name; (void)v10049;
const BV v10050=b_concat(v10048,v10049); (void)v10050;
const BV v10051=bt(" conflicts with a LanFlow function"); (void)v10051;
const BV v10052=b_concat(v10050,v10051); (void)v10052;
const BV v10053=f_pendingError(v10047, v10052); (void)v10053;
}
}
const BV v10054=x_c; (void)v10054;
const BV v10055=bt("fn:"); (void)v10055;
const BV v10056=x_name; (void)v10056;
const BV v10057=b_concat(v10055,v10056); (void)v10057;
const BV v10058=x_n; (void)v10058;
const BV v10059=f_mark(v10054, v10057, v10058); (void)v10059;
const BV v10060=x_c; (void)v10060;
const BV v10061=x_c; (void)v10061;
const BV v10062=x_n; (void)v10062;
const BV v10063=b_num("2"); (void)v10063;
const BV v10064=f_child(v10061, v10062, v10063); (void)v10064;
const BV v10065=b_num("0"); (void)v10065;
const BV v10066=f_child(v10060, v10064, v10065); (void)v10066;
BV x_param=v10066; (void)x_param;
for(;;){
const BV v10067=x_param; (void)v10067;
const BV v10068=b_num("0"); (void)v10068;
const BV v10069=bb(b_cmp(v10067,v10068)!=0); (void)v10069;
if(!v10069.i)break;
const BV v10070=x_c; (void)v10070;
const BV v10071=x_param; (void)v10071;
const BV v10072=b_num("2"); (void)v10072;
const BV v10073=f_typeAt(v10070, v10071, v10072); (void)v10073;
BV x_ty=v10073; (void)x_ty;
const BV v10074=x_ty; (void)v10074;
const BV v10075=f_ffiType(v10074); (void)v10075;
const BV v10076=bb(!v10075.i); (void)v10076;
BV v10077=v10076;
if(!v10076.i){
const BV v10078=x_ty; (void)v10078;
const BV v10079=bt("Unit"); (void)v10079;
const BV v10080=bb(b_cmp(v10078,v10079)==0); (void)v10080;
v10077=v10080;}
const BV v10081=v10077; (void)v10081;
if(v10081.i){
const BV v10082=x_c; (void)v10082;
const BV v10083=bt("extern "); (void)v10083;
const BV v10084=x_name; (void)v10084;
const BV v10085=b_concat(v10083,v10084); (void)v10085;
const BV v10086=bt(" parameter "); (void)v10086;
const BV v10087=b_concat(v10085,v10086); (void)v10087;
const BV v10088=x_c; (void)v10088;
const BV v10089=x_param; (void)v10089;
const BV v10090=b_num("1"); (void)v10090;
const BV v10091=f_atom(v10088, v10089, v10090); (void)v10091;
const BV v10092=b_concat(v10087,v10091); (void)v10092;
const BV v10093=bt(" has non-FFI type "); (void)v10093;
const BV v10094=b_concat(v10092,v10093); (void)v10094;
const BV v10095=x_ty; (void)v10095;
const BV v10096=b_concat(v10094,v10095); (void)v10096;
const BV v10097=f_pendingError(v10082, v10096); (void)v10097;
}
const BV v10098=x_c; (void)v10098;
const BV v10099=x_param; (void)v10099;
const BV v10100=f_sibling(v10098, v10099); (void)v10100;
x_param=v10100;
}
const BV v10101=x_c; (void)v10101;
const BV v10102=x_n; (void)v10102;
const BV v10103=b_num("3"); (void)v10103;
const BV v10104=f_typeAt(v10101, v10102, v10103); (void)v10104;
BV x_result=v10104; (void)x_result;
const BV v10105=x_result; (void)v10105;
const BV v10106=f_ffiType(v10105); (void)v10106;
const BV v10107=bb(!v10106.i); (void)v10107;
if(v10107.i){
const BV v10108=x_c; (void)v10108;
const BV v10109=bt("extern "); (void)v10109;
const BV v10110=x_name; (void)v10110;
const BV v10111=b_concat(v10109,v10110); (void)v10111;
const BV v10112=bt(" returns non-FFI type "); (void)v10112;
const BV v10113=b_concat(v10111,v10112); (void)v10113;
const BV v10114=x_result; (void)v10114;
const BV v10115=b_concat(v10113,v10114); (void)v10115;
const BV v10116=f_pendingError(v10108, v10115); (void)v10116;
}
const BV v10117=x_c; (void)v10117;
const BV v10118=x_n; (void)v10118;
const BV v10119=f_sibling(v10117, v10118); (void)v10119;
x_n=v10119;
}
BV v10121=b_group(B_ARRAY,3);
const BV v10122=b_num("1"); (void)v10122;
v10121.items[0]=v10122;
const BV v10123=b_num("8"); (void)v10123;
v10121.items[1]=v10123;
const BV v10124=b_num("9"); (void)v10124;
v10121.items[2]=v10124;
const BV v10125=v10121; (void)v10125;
for(int v10120=0;v10120<v10125.len;v10120++){
BV x_index=v10125.items[v10120]; (void)x_index;
const BV v10126=x_c; (void)v10126;
const BV v10127=x_c; (void)v10127;
const BV v10128=b_num("1"); (void)v10128;
const BV v10129=x_index; (void)v10129;
const BV v10130=f_child(v10127, v10128, v10129); (void)v10130;
const BV v10131=b_num("0"); (void)v10131;
const BV v10132=f_child(v10126, v10130, v10131); (void)v10132;
x_n=v10132;
for(;;){
const BV v10133=x_n; (void)v10133;
const BV v10134=b_num("0"); (void)v10134;
const BV v10135=bb(b_cmp(v10133,v10134)!=0); (void)v10135;
BV v10136=v10135;
if(v10135.i){
const BV v10137=x_c; (void)v10137;
const BV v10138=b_field(v10137,3); (void)v10138;
const BV v10139=bt("!"); (void)v10139;
const BV v10140=b_at(v10138,v10139); (void)v10140;
const BV v10141=bt(""); (void)v10141;
const BV v10142=bb(b_cmp(v10140,v10141)==0); (void)v10142;
v10136=v10142;}
const BV v10143=v10136; (void)v10143;
if(!v10143.i)break;
const BV v10144=x_index; (void)v10144;
const BV v10145=b_num("8"); (void)v10145;
const BV v10146=bb(b_cmp(v10144,v10145)==0); (void)v10146;
if(v10146.i){
const BV v10147=x_c; (void)v10147;
const BV v10148=x_c; (void)v10148;
const BV v10149=x_n; (void)v10149;
const BV v10150=b_num("3"); (void)v10150;
const BV v10151=f_child(v10148, v10149, v10150); (void)v10151;
const BV v10152=b_num("0"); (void)v10152;
const BV v10153=f_child(v10147, v10151, v10152); (void)v10153;
BV x_m=v10153; (void)x_m;
for(;;){
const BV v10154=x_m; (void)v10154;
const BV v10155=b_num("0"); (void)v10155;
const BV v10156=bb(b_cmp(v10154,v10155)!=0); (void)v10156;
if(!v10156.i)break;
const BV v10157=x_c; (void)v10157;
const BV v10158=x_m; (void)v10158;
const BV v10159=f_checkBody(v10157, v10158); (void)v10159;
const BV v10160=x_c; (void)v10160;
const BV v10161=x_m; (void)v10161;
const BV v10162=f_sibling(v10160, v10161); (void)v10162;
x_m=v10162;
}
}else{
const BV v10163=x_c; (void)v10163;
const BV v10164=x_n; (void)v10164;
const BV v10165=f_checkBody(v10163, v10164); (void)v10165;
}
const BV v10166=x_c; (void)v10166;
const BV v10167=x_n; (void)v10167;
const BV v10168=f_sibling(v10166, v10167); (void)v10168;
x_n=v10168;
}
}
const BV v10169=x_c; (void)v10169;
const BV v10170=b_field(v10169,3); (void)v10170;
const BV v10171=bt("!"); (void)v10171;
const BV v10172=b_at(v10170,v10171); (void)v10172;
const BV v10173=bt(""); (void)v10173;
const BV v10174=bb(b_cmp(v10172,v10173)!=0); (void)v10174;
if(v10174.i){
const BV v10175=x_c; (void)v10175;
const BV v10176=b_field(v10175,3); (void)v10176;
const BV v10177=bt("!"); (void)v10177;
const BV v10178=b_at(v10176,v10177); (void)v10178;
return v10178;
}
const BV v10179=x_c; (void)v10179;
const BV v10180=f_resolveEffects(v10179); (void)v10180;
const BV v10181=x_c; (void)v10181;
const BV v10182=b_field(v10181,3); (void)v10182;
const BV v10183=bt("!"); (void)v10183;
const BV v10184=b_at(v10182,v10183); (void)v10184;
const BV v10185=bt(""); (void)v10185;
const BV v10186=bb(b_cmp(v10184,v10185)!=0); (void)v10186;
if(v10186.i){
const BV v10187=x_c; (void)v10187;
const BV v10188=b_field(v10187,3); (void)v10188;
const BV v10189=bt("!"); (void)v10189;
const BV v10190=b_at(v10188,v10189); (void)v10190;
return v10190;
}
const BV v10191=x_c; (void)v10191;
const BV v10192=bt("pending"); (void)v10192;
const BV v10193=f_fact(v10191, v10192); (void)v10193;
return v10193;
return bi(0);}
BV f_emptyLoans(BV x_params, BV x_returnsRef){
(void)x_params;
(void)x_returnsRef;
BV v10194=b_group(B_RECORD,9);
const BV v10195=b_num("0"); (void)v10195;
v10194.items[0]=v10195;
const BV v10196=b_map(); (void)v10196;
const BV v10197=b_num("0"); (void)v10197;
const BV v10198=b_num("0"); (void)v10198;
b_put(v10196,v10197,v10198);
v10194.items[1]=v10196;
const BV v10199=b_map(); (void)v10199;
const BV v10200=b_num("0"); (void)v10200;
const BV v10201=bt(""); (void)v10201;
b_put(v10199,v10200,v10201);
v10194.items[2]=v10199;
const BV v10202=b_map(); (void)v10202;
const BV v10203=b_num("0"); (void)v10203;
const BV v10204=bt(""); (void)v10204;
b_put(v10202,v10203,v10204);
v10194.items[3]=v10202;
const BV v10205=b_map(); (void)v10205;
const BV v10206=b_num("0"); (void)v10206;
const BV v10207=bt(""); (void)v10207;
b_put(v10205,v10206,v10207);
v10194.items[4]=v10205;
const BV v10208=b_map(); (void)v10208;
const BV v10209=b_num("0"); (void)v10209;
const BV v10210=bb(0); (void)v10210;
b_put(v10208,v10209,v10210);
v10194.items[5]=v10208;
const BV v10211=x_params; (void)v10211;
v10194.items[6]=v10211;
const BV v10212=x_returnsRef; (void)v10212;
v10194.items[7]=v10212;
const BV v10213=b_map(); (void)v10213;
const BV v10214=b_num("0"); (void)v10214;
const BV v10215=b_num("0"); (void)v10215;
b_put(v10213,v10214,v10215);
v10194.items[8]=v10213;
const BV v10216=v10194; (void)v10216;
return v10216;
return bi(0);}
BV f_loanAdd(BV x_l, BV x_name, BV x_owner, BV x_path, BV x_exclusive){
(void)x_l;
(void)x_name;
(void)x_owner;
(void)x_path;
(void)x_exclusive;
const BV v10217=x_l; (void)v10217;
BV x_out=v10217; (void)x_out;
const BV v10218=x_l; (void)v10218;
const BV v10219=b_field(v10218,8); (void)v10219;
BV x_serial=v10219; (void)x_serial;
const BV v10220=x_serial; (void)v10220;
const BV v10221=b_num("0"); (void)v10221;
const BV v10222=b_at(v10220,v10221); (void)v10222;
const BV v10223=b_num("1"); (void)v10223;
const BV v10224=bi((int32_t)((uint32_t)v10222.i+(uint32_t)v10223.i)); (void)v10224;
BV x_id=v10224; (void)x_id;
const BV v10225=x_serial; (void)v10225;
const BV v10226=b_num("0"); (void)v10226;
const BV v10227=x_id; (void)v10227;
b_put(v10225,v10226,v10227);
const BV v10228=x_l; (void)v10228;
const BV v10229=b_field(v10228,2); (void)v10229;
BV x_refs=v10229; (void)x_refs;
const BV v10230=x_l; (void)v10230;
const BV v10231=b_field(v10230,3); (void)v10231;
BV x_roots=v10231; (void)x_roots;
const BV v10232=x_l; (void)v10232;
const BV v10233=b_field(v10232,4); (void)v10233;
BV x_paths=v10233; (void)x_paths;
const BV v10234=x_l; (void)v10234;
const BV v10235=b_field(v10234,5); (void)v10235;
BV x_flags=v10235; (void)x_flags;
const BV v10236=x_l; (void)v10236;
const BV v10237=b_field(v10236,1); (void)v10237;
BV x_links=v10237; (void)x_links;
const BV v10238=x_refs; (void)v10238;
const BV v10239=x_id; (void)v10239;
const BV v10240=x_name; (void)v10240;
b_put(v10238,v10239,v10240);
const BV v10241=x_roots; (void)v10241;
const BV v10242=x_id; (void)v10242;
const BV v10243=x_owner; (void)v10243;
b_put(v10241,v10242,v10243);
const BV v10244=x_paths; (void)v10244;
const BV v10245=x_id; (void)v10245;
const BV v10246=x_path; (void)v10246;
b_put(v10244,v10245,v10246);
const BV v10247=x_flags; (void)v10247;
const BV v10248=x_id; (void)v10248;
const BV v10249=x_exclusive; (void)v10249;
b_put(v10247,v10248,v10249);
const BV v10250=x_links; (void)v10250;
const BV v10251=x_id; (void)v10251;
const BV v10252=x_l; (void)v10252;
const BV v10253=b_field(v10252,0); (void)v10253;
b_put(v10250,v10251,v10253);
const BV v10254=x_id; (void)v10254;
x_out=b_with(x_out,0,v10254);
const BV v10255=x_out; (void)v10255;
return v10255;
return bi(0);}
BV f_loanFind(BV x_l, BV x_name){
(void)x_l;
(void)x_name;
const BV v10256=x_l; (void)v10256;
const BV v10257=b_field(v10256,0); (void)v10257;
BV x_i=v10257; (void)x_i;
for(;;){
const BV v10258=x_i; (void)v10258;
const BV v10259=b_num("0"); (void)v10259;
const BV v10260=bb(b_cmp(v10258,v10259)!=0); (void)v10260;
if(!v10260.i)break;
const BV v10261=x_l; (void)v10261;
const BV v10262=b_field(v10261,2); (void)v10262;
const BV v10263=x_i; (void)v10263;
const BV v10264=b_at(v10262,v10263); (void)v10264;
const BV v10265=x_name; (void)v10265;
const BV v10266=bb(b_cmp(v10264,v10265)==0); (void)v10266;
if(v10266.i){
const BV v10267=x_i; (void)v10267;
return v10267;
}
const BV v10268=x_l; (void)v10268;
const BV v10269=b_field(v10268,1); (void)v10269;
const BV v10270=x_i; (void)v10270;
const BV v10271=b_at(v10269,v10270); (void)v10271;
x_i=v10271;
}
const BV v10272=b_num("0"); (void)v10272;
return v10272;
return bi(0);}
BV f_segmentEnd(BV x_path, BV x_start){
(void)x_path;
(void)x_start;
const BV v10273=x_start; (void)v10273;
BV x_i=v10273; (void)x_i;
for(;;){
const BV v10274=x_i; (void)v10274;
const BV v10275=x_path; (void)v10275;
const BV v10276=b_text_len(v10275); (void)v10276;
const BV v10277=bb(b_cmp(v10274,v10276)<0); (void)v10277;
BV v10278=v10277;
if(v10277.i){
const BV v10279=x_path; (void)v10279;
const BV v10280=x_i; (void)v10280;
const BV v10281=b_text_byte_at(v10279, v10280); (void)v10281;
const BV v10282=b_num("47"); (void)v10282;
const BV v10283=bb(b_cmp(v10281,v10282)!=0); (void)v10283;
v10278=v10283;}
const BV v10284=v10278; (void)v10284;
if(!v10284.i)break;
const BV v10285=x_i; (void)v10285;
const BV v10286=b_num("1"); (void)v10286;
const BV v10287=bi((int32_t)((uint32_t)v10285.i+(uint32_t)v10286.i)); (void)v10287;
x_i=v10287;
}
const BV v10288=x_i; (void)v10288;
return v10288;
return bi(0);}
BV f_overlap(BV x_a, BV x_b){
(void)x_a;
(void)x_b;
const BV v10289=b_num("0"); (void)v10289;
BV x_i=v10289; (void)x_i;
const BV v10290=b_num("0"); (void)v10290;
BV x_j=v10290; (void)x_j;
for(;;){
const BV v10291=x_i; (void)v10291;
const BV v10292=x_a; (void)v10292;
const BV v10293=b_text_len(v10292); (void)v10293;
const BV v10294=bb(b_cmp(v10291,v10293)<0); (void)v10294;
BV v10295=v10294;
if(v10294.i){
const BV v10296=x_j; (void)v10296;
const BV v10297=x_b; (void)v10297;
const BV v10298=b_text_len(v10297); (void)v10298;
const BV v10299=bb(b_cmp(v10296,v10298)<0); (void)v10299;
v10295=v10299;}
const BV v10300=v10295; (void)v10300;
if(!v10300.i)break;
const BV v10301=x_a; (void)v10301;
const BV v10302=x_i; (void)v10302;
const BV v10303=f_segmentEnd(v10301, v10302); (void)v10303;
BV x_x=v10303; (void)x_x;
const BV v10304=x_b; (void)v10304;
const BV v10305=x_j; (void)v10305;
const BV v10306=f_segmentEnd(v10304, v10305); (void)v10306;
BV x_y=v10306; (void)x_y;
const BV v10307=x_a; (void)v10307;
const BV v10308=x_i; (void)v10308;
const BV v10309=x_x; (void)v10309;
const BV v10310=b_text_slice(v10307, v10308, v10309); (void)v10310;
BV x_u=v10310; (void)x_u;
const BV v10311=x_b; (void)v10311;
const BV v10312=x_j; (void)v10312;
const BV v10313=x_y; (void)v10313;
const BV v10314=b_text_slice(v10311, v10312, v10313); (void)v10314;
BV x_v=v10314; (void)x_v;
const BV v10315=x_u; (void)v10315;
const BV v10316=bt("*"); (void)v10316;
const BV v10317=bb(b_cmp(v10315,v10316)!=0); (void)v10317;
BV v10318=v10317;
if(v10317.i){
const BV v10319=x_v; (void)v10319;
const BV v10320=bt("*"); (void)v10320;
const BV v10321=bb(b_cmp(v10319,v10320)!=0); (void)v10321;
v10318=v10321;}
const BV v10322=v10318; (void)v10322;
BV v10323=v10322;
if(v10322.i){
const BV v10324=x_u; (void)v10324;
const BV v10325=x_v; (void)v10325;
const BV v10326=bb(b_cmp(v10324,v10325)!=0); (void)v10326;
v10323=v10326;}
const BV v10327=v10323; (void)v10327;
if(v10327.i){
const BV v10328=bb(0); (void)v10328;
return v10328;
}
const BV v10329=x_x; (void)v10329;
const BV v10330=b_num("1"); (void)v10330;
const BV v10331=bi((int32_t)((uint32_t)v10329.i+(uint32_t)v10330.i)); (void)v10331;
x_i=v10331;
const BV v10332=x_y; (void)v10332;
const BV v10333=b_num("1"); (void)v10333;
const BV v10334=bi((int32_t)((uint32_t)v10332.i+(uint32_t)v10333.i)); (void)v10334;
x_j=v10334;
}
const BV v10335=bb(1); (void)v10335;
return v10335;
return bi(0);}
BV f_placeOf(BV x_c, BV x_l, BV x_n, BV x_resolve){
(void)x_c;
(void)x_l;
(void)x_n;
(void)x_resolve;
const BV v10336=x_c; (void)v10336;
const BV v10337=x_n; (void)v10337;
const BV v10338=f_tag(v10336, v10337); (void)v10338;
BV x_kind=v10338; (void)x_kind;
const BV v10339=x_c; (void)v10339;
const BV v10340=x_n; (void)v10340;
const BV v10341=b_num("1"); (void)v10341;
const BV v10342=f_child(v10339, v10340, v10341); (void)v10342;
BV x_a=v10342; (void)x_a;
const BV v10343=x_kind; (void)v10343;
const BV v10344=bt("NameExpr"); (void)v10344;
const BV v10345=bb(b_cmp(v10343,v10344)==0); (void)v10345;
if(v10345.i){
const BV v10346=x_c; (void)v10346;
const BV v10347=b_field(v10346,0); (void)v10347;
const BV v10348=x_a; (void)v10348;
const BV v10349=b_at(v10347,v10348); (void)v10349;
BV x_name=v10349; (void)x_name;
const BV v10350=x_resolve; (void)v10350;
if(v10350.i){
const BV v10351=x_l; (void)v10351;
const BV v10352=x_name; (void)v10352;
const BV v10353=f_loanFind(v10351, v10352); (void)v10353;
BV x_id=v10353; (void)x_id;
const BV v10354=x_id; (void)v10354;
const BV v10355=b_num("0"); (void)v10355;
const BV v10356=bb(b_cmp(v10354,v10355)!=0); (void)v10356;
BV v10357=v10356;
if(v10356.i){
const BV v10358=x_l; (void)v10358;
const BV v10359=b_field(v10358,3); (void)v10359;
const BV v10360=x_id; (void)v10360;
const BV v10361=b_at(v10359,v10360); (void)v10361;
const BV v10362=b_num("0"); (void)v10362;
const BV v10363=b_text_byte_at(v10361, v10362); (void)v10363;
const BV v10364=b_num("35"); (void)v10364;
const BV v10365=bb(b_cmp(v10363,v10364)!=0); (void)v10365;
v10357=v10365;}
const BV v10366=v10357; (void)v10366;
if(v10366.i){
const BV v10367=x_l; (void)v10367;
const BV v10368=b_field(v10367,1); (void)v10368;
const BV v10369=x_id; (void)v10369;
const BV v10370=b_at(v10368,v10369); (void)v10370;
BV x_j=v10370; (void)x_j;
for(;;){
const BV v10371=x_j; (void)v10371;
const BV v10372=b_num("0"); (void)v10372;
const BV v10373=bb(b_cmp(v10371,v10372)!=0); (void)v10373;
if(!v10373.i)break;
const BV v10374=x_l; (void)v10374;
const BV v10375=b_field(v10374,2); (void)v10375;
const BV v10376=x_j; (void)v10376;
const BV v10377=b_at(v10375,v10376); (void)v10377;
const BV v10378=x_name; (void)v10378;
const BV v10379=bb(b_cmp(v10377,v10378)==0); (void)v10379;
if(v10379.i){
BV v10380=b_group(B_RECORD,2);
const BV v10381=x_name; (void)v10381;
v10380.items[0]=v10381;
const BV v10382=bt(""); (void)v10382;
v10380.items[1]=v10382;
const BV v10383=v10380; (void)v10383;
return v10383;
}
const BV v10384=x_l; (void)v10384;
const BV v10385=b_field(v10384,1); (void)v10385;
const BV v10386=x_j; (void)v10386;
const BV v10387=b_at(v10385,v10386); (void)v10387;
x_j=v10387;
}
BV v10388=b_group(B_RECORD,2);
const BV v10389=x_l; (void)v10389;
const BV v10390=b_field(v10389,3); (void)v10390;
const BV v10391=x_id; (void)v10391;
const BV v10392=b_at(v10390,v10391); (void)v10392;
v10388.items[0]=v10392;
const BV v10393=x_l; (void)v10393;
const BV v10394=b_field(v10393,4); (void)v10394;
const BV v10395=x_id; (void)v10395;
const BV v10396=b_at(v10394,v10395); (void)v10396;
v10388.items[1]=v10396;
const BV v10397=v10388; (void)v10397;
return v10397;
}
}
BV v10398=b_group(B_RECORD,2);
const BV v10399=x_name; (void)v10399;
v10398.items[0]=v10399;
const BV v10400=bt(""); (void)v10400;
v10398.items[1]=v10400;
const BV v10401=v10398; (void)v10401;
return v10401;
}
const BV v10402=x_kind; (void)v10402;
const BV v10403=bt("BorrowExpr"); (void)v10403;
const BV v10404=bb(b_cmp(v10402,v10403)==0); (void)v10404;
BV v10405=v10404;
if(!v10404.i){
const BV v10406=x_kind; (void)v10406;
const BV v10407=bt("DerefExpr"); (void)v10407;
const BV v10408=bb(b_cmp(v10406,v10407)==0); (void)v10408;
v10405=v10408;}
const BV v10409=v10405; (void)v10409;
if(v10409.i){
const BV v10410=x_c; (void)v10410;
const BV v10411=x_l; (void)v10411;
const BV v10412=x_a; (void)v10412;
const BV v10413=x_resolve; (void)v10413;
const BV v10414=f_placeOf(v10410, v10411, v10412, v10413); (void)v10414;
return v10414;
}
const BV v10415=x_kind; (void)v10415;
const BV v10416=bt("FieldExpr"); (void)v10416;
const BV v10417=bb(b_cmp(v10415,v10416)==0); (void)v10417;
BV v10418=v10417;
if(!v10417.i){
const BV v10419=x_kind; (void)v10419;
const BV v10420=bt("IndexExpr"); (void)v10420;
const BV v10421=bb(b_cmp(v10419,v10420)==0); (void)v10421;
v10418=v10421;}
const BV v10422=v10418; (void)v10422;
if(v10422.i){
const BV v10423=x_c; (void)v10423;
const BV v10424=x_l; (void)v10424;
const BV v10425=x_a; (void)v10425;
const BV v10426=x_resolve; (void)v10426;
const BV v10427=f_placeOf(v10423, v10424, v10425, v10426); (void)v10427;
BV x_p=v10427; (void)x_p;
const BV v10428=x_c; (void)v10428;
const BV v10429=x_n; (void)v10429;
const BV v10430=b_num("2"); (void)v10430;
const BV v10431=f_atom(v10428, v10429, v10430); (void)v10431;
BV x_field=v10431; (void)x_field;
const BV v10432=x_kind; (void)v10432;
const BV v10433=bt("IndexExpr"); (void)v10433;
const BV v10434=bb(b_cmp(v10432,v10433)==0); (void)v10434;
if(v10434.i){
const BV v10435=bt("*"); (void)v10435;
x_field=v10435;
}
const BV v10436=x_p; (void)v10436;
const BV v10437=b_field(v10436,1); (void)v10437;
const BV v10438=x_field; (void)v10438;
const BV v10439=b_concat(v10437,v10438); (void)v10439;
const BV v10440=bt("/"); (void)v10440;
const BV v10441=b_concat(v10439,v10440); (void)v10441;
x_p=b_with(x_p,1,v10441);
const BV v10442=x_p; (void)v10442;
return v10442;
}
BV v10443=b_group(B_RECORD,2);
const BV v10444=bt(""); (void)v10444;
v10443.items[0]=v10444;
const BV v10445=bt(""); (void)v10445;
v10443.items[1]=v10445;
const BV v10446=v10443; (void)v10446;
return v10446;
return bi(0);}
BV f_loanAccess(BV x_c, BV x_l, BV x_owner, BV x_path, BV x_action){
(void)x_c;
(void)x_l;
(void)x_owner;
(void)x_path;
(void)x_action;
const BV v10447=x_l; (void)v10447;
const BV v10448=b_field(v10447,0); (void)v10448;
BV x_i=v10448; (void)x_i;
for(;;){
const BV v10449=x_i; (void)v10449;
const BV v10450=b_num("0"); (void)v10450;
const BV v10451=bb(b_cmp(v10449,v10450)!=0); (void)v10451;
if(!v10451.i)break;
const BV v10452=x_l; (void)v10452;
const BV v10453=b_field(v10452,3); (void)v10453;
const BV v10454=x_i; (void)v10454;
const BV v10455=b_at(v10453,v10454); (void)v10455;
const BV v10456=x_owner; (void)v10456;
const BV v10457=bb(b_cmp(v10455,v10456)==0); (void)v10457;
BV v10458=v10457;
if(v10457.i){
const BV v10459=x_l; (void)v10459;
const BV v10460=b_field(v10459,4); (void)v10460;
const BV v10461=x_i; (void)v10461;
const BV v10462=b_at(v10460,v10461); (void)v10462;
const BV v10463=x_path; (void)v10463;
const BV v10464=f_overlap(v10462, v10463); (void)v10464;
v10458=v10464;}
const BV v10465=v10458; (void)v10465;
if(v10465.i){
const BV v10466=x_action; (void)v10466;
const BV v10467=bt("exclusive"); (void)v10467;
const BV v10468=bb(b_cmp(v10466,v10467)==0); (void)v10468;
BV v10469=v10468;
if(!v10468.i){
const BV v10470=x_action; (void)v10470;
const BV v10471=bt("shared"); (void)v10471;
const BV v10472=bb(b_cmp(v10470,v10471)==0); (void)v10472;
v10469=v10472;}
const BV v10473=v10469; (void)v10473;
if(v10473.i){
const BV v10474=x_action; (void)v10474;
const BV v10475=bt("exclusive"); (void)v10475;
const BV v10476=bb(b_cmp(v10474,v10475)==0); (void)v10476;
BV v10477=v10476;
if(!v10476.i){
const BV v10478=x_l; (void)v10478;
const BV v10479=b_field(v10478,5); (void)v10479;
const BV v10480=x_i; (void)v10480;
const BV v10481=b_at(v10479,v10480); (void)v10481;
v10477=v10481;}
const BV v10482=v10477; (void)v10482;
if(v10482.i){
const BV v10483=x_c; (void)v10483;
const BV v10484=bt("cannot borrow already borrowed binding "); (void)v10484;
const BV v10485=x_owner; (void)v10485;
const BV v10486=b_concat(v10484,v10485); (void)v10486;
const BV v10487=f_reject(v10483, v10486); (void)v10487;
}
}else{
const BV v10488=x_action; (void)v10488;
const BV v10489=bt("read"); (void)v10489;
const BV v10490=bb(b_cmp(v10488,v10489)!=0); (void)v10490;
BV v10491=v10490;
if(!v10490.i){
const BV v10492=x_l; (void)v10492;
const BV v10493=b_field(v10492,5); (void)v10493;
const BV v10494=x_i; (void)v10494;
const BV v10495=b_at(v10493,v10494); (void)v10495;
v10491=v10495;}
const BV v10496=v10491; (void)v10496;
if(v10496.i){
const BV v10497=x_c; (void)v10497;
const BV v10498=bt("cannot "); (void)v10498;
const BV v10499=x_action; (void)v10499;
const BV v10500=b_concat(v10498,v10499); (void)v10500;
const BV v10501=bt(" borrowed binding "); (void)v10501;
const BV v10502=b_concat(v10500,v10501); (void)v10502;
const BV v10503=x_owner; (void)v10503;
const BV v10504=b_concat(v10502,v10503); (void)v10504;
const BV v10505=f_reject(v10497, v10504); (void)v10505;
}
}
}
const BV v10506=x_l; (void)v10506;
const BV v10507=b_field(v10506,1); (void)v10507;
const BV v10508=x_i; (void)v10508;
const BV v10509=b_at(v10507,v10508); (void)v10509;
x_i=v10509;
}
return bi(0);}
BV f_inferred(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v10510=x_c; (void)v10510;
const BV v10511=bt("ty"); (void)v10511;
const BV v10512=x_n; (void)v10512;
const BV v10513=b_int_to_text(v10512); (void)v10513;
const BV v10514=b_concat(v10511,v10513); (void)v10514;
const BV v10515=f_fact(v10510, v10514); (void)v10515;
return v10515;
return bi(0);}
BV f_origins(BV x_c, BV x_l, BV x_n, BV x_acc, BV x_force){
(void)x_c;
(void)x_l;
(void)x_n;
(void)x_acc;
(void)x_force;
const BV v10516=x_acc; (void)v10516;
BV x_out=v10516; (void)x_out;
const BV v10517=x_c; (void)v10517;
const BV v10518=x_n; (void)v10518;
const BV v10519=f_tag(v10517, v10518); (void)v10519;
BV x_kind=v10519; (void)x_kind;
const BV v10520=x_c; (void)v10520;
const BV v10521=x_n; (void)v10521;
const BV v10522=b_num("1"); (void)v10522;
const BV v10523=f_child(v10520, v10521, v10522); (void)v10523;
BV x_a=v10523; (void)x_a;
const BV v10524=x_c; (void)v10524;
const BV v10525=x_n; (void)v10525;
const BV v10526=b_num("2"); (void)v10526;
const BV v10527=f_child(v10524, v10525, v10526); (void)v10527;
BV x_b=v10527; (void)x_b;
const BV v10528=x_kind; (void)v10528;
const BV v10529=bt("BorrowExpr"); (void)v10529;
const BV v10530=bb(b_cmp(v10528,v10529)==0); (void)v10530;
if(v10530.i){
const BV v10531=x_c; (void)v10531;
const BV v10532=x_l; (void)v10532;
const BV v10533=x_a; (void)v10533;
const BV v10534=bb(1); (void)v10534;
const BV v10535=f_placeOf(v10531, v10532, v10533, v10534); (void)v10535;
BV x_p=v10535; (void)x_p;
const BV v10536=x_p; (void)v10536;
const BV v10537=b_field(v10536,0); (void)v10537;
const BV v10538=bt(""); (void)v10538;
const BV v10539=bb(b_cmp(v10537,v10538)==0); (void)v10539;
if(v10539.i){
const BV v10540=bt("#"); (void)v10540;
const BV v10541=x_n; (void)v10541;
const BV v10542=b_int_to_text(v10541); (void)v10542;
const BV v10543=b_concat(v10540,v10542); (void)v10543;
x_p=b_with(x_p,0,v10543);
const BV v10544=bt(""); (void)v10544;
x_p=b_with(x_p,1,v10544);
}
const BV v10545=x_out; (void)v10545;
const BV v10546=bt(""); (void)v10546;
const BV v10547=x_p; (void)v10547;
const BV v10548=b_field(v10547,0); (void)v10548;
const BV v10549=x_p; (void)v10549;
const BV v10550=b_field(v10549,1); (void)v10550;
const BV v10551=x_force; (void)v10551;
BV v10552=v10551;
if(!v10551.i){
const BV v10553=x_c; (void)v10553;
const BV v10554=b_field(v10553,0); (void)v10554;
const BV v10555=x_b; (void)v10555;
const BV v10556=b_at(v10554,v10555); (void)v10556;
const BV v10557=bt("true"); (void)v10557;
const BV v10558=bb(b_cmp(v10556,v10557)==0); (void)v10558;
v10552=v10558;}
const BV v10559=v10552; (void)v10559;
const BV v10560=f_loanAdd(v10545, v10546, v10548, v10550, v10559); (void)v10560;
return v10560;
}
const BV v10561=x_kind; (void)v10561;
const BV v10562=bt("NameExpr"); (void)v10562;
const BV v10563=bb(b_cmp(v10561,v10562)==0); (void)v10563;
if(v10563.i){
const BV v10564=x_l; (void)v10564;
const BV v10565=b_field(v10564,0); (void)v10565;
BV x_i=v10565; (void)x_i;
for(;;){
const BV v10566=x_i; (void)v10566;
const BV v10567=b_num("0"); (void)v10567;
const BV v10568=bb(b_cmp(v10566,v10567)!=0); (void)v10568;
if(!v10568.i)break;
const BV v10569=x_l; (void)v10569;
const BV v10570=b_field(v10569,2); (void)v10570;
const BV v10571=x_i; (void)v10571;
const BV v10572=b_at(v10570,v10571); (void)v10572;
const BV v10573=x_c; (void)v10573;
const BV v10574=b_field(v10573,0); (void)v10574;
const BV v10575=x_a; (void)v10575;
const BV v10576=b_at(v10574,v10575); (void)v10576;
const BV v10577=bb(b_cmp(v10572,v10576)==0); (void)v10577;
if(v10577.i){
const BV v10578=x_out; (void)v10578;
const BV v10579=bt(""); (void)v10579;
const BV v10580=x_l; (void)v10580;
const BV v10581=b_field(v10580,3); (void)v10581;
const BV v10582=x_i; (void)v10582;
const BV v10583=b_at(v10581,v10582); (void)v10583;
const BV v10584=x_l; (void)v10584;
const BV v10585=b_field(v10584,4); (void)v10585;
const BV v10586=x_i; (void)v10586;
const BV v10587=b_at(v10585,v10586); (void)v10587;
const BV v10588=x_force; (void)v10588;
BV v10589=v10588;
if(!v10588.i){
const BV v10590=x_l; (void)v10590;
const BV v10591=b_field(v10590,5); (void)v10591;
const BV v10592=x_i; (void)v10592;
const BV v10593=b_at(v10591,v10592); (void)v10593;
v10589=v10593;}
const BV v10594=v10589; (void)v10594;
const BV v10595=f_loanAdd(v10578, v10579, v10583, v10587, v10594); (void)v10595;
x_out=v10595;
}
const BV v10596=x_l; (void)v10596;
const BV v10597=b_field(v10596,1); (void)v10597;
const BV v10598=x_i; (void)v10598;
const BV v10599=b_at(v10597,v10598); (void)v10599;
x_i=v10599;
}
}else{
const BV v10600=x_kind; (void)v10600;
const BV v10601=bt("IfExpr"); (void)v10601;
const BV v10602=bb(b_cmp(v10600,v10601)==0); (void)v10602;
if(v10602.i){
const BV v10603=x_c; (void)v10603;
const BV v10604=x_l; (void)v10604;
const BV v10605=x_b; (void)v10605;
const BV v10606=x_out; (void)v10606;
const BV v10607=x_force; (void)v10607;
const BV v10608=f_origins(v10603, v10604, v10605, v10606, v10607); (void)v10608;
x_out=v10608;
const BV v10609=x_c; (void)v10609;
const BV v10610=x_l; (void)v10610;
const BV v10611=x_c; (void)v10611;
const BV v10612=x_n; (void)v10612;
const BV v10613=b_num("3"); (void)v10613;
const BV v10614=f_child(v10611, v10612, v10613); (void)v10614;
const BV v10615=x_out; (void)v10615;
const BV v10616=x_force; (void)v10616;
const BV v10617=f_origins(v10609, v10610, v10614, v10615, v10616); (void)v10617;
x_out=v10617;
}else{
const BV v10618=x_kind; (void)v10618;
const BV v10619=bt("MatchExpr"); (void)v10619;
const BV v10620=bb(b_cmp(v10618,v10619)==0); (void)v10620;
if(v10620.i){
const BV v10621=x_c; (void)v10621;
const BV v10622=x_b; (void)v10622;
const BV v10623=b_num("0"); (void)v10623;
const BV v10624=f_child(v10621, v10622, v10623); (void)v10624;
BV x_arm=v10624; (void)x_arm;
for(;;){
const BV v10625=x_arm; (void)v10625;
const BV v10626=b_num("0"); (void)v10626;
const BV v10627=bb(b_cmp(v10625,v10626)!=0); (void)v10627;
if(!v10627.i)break;
const BV v10628=x_c; (void)v10628;
const BV v10629=x_l; (void)v10629;
const BV v10630=x_c; (void)v10630;
const BV v10631=x_arm; (void)v10631;
const BV v10632=b_num("2"); (void)v10632;
const BV v10633=f_child(v10630, v10631, v10632); (void)v10633;
const BV v10634=x_out; (void)v10634;
const BV v10635=x_force; (void)v10635;
const BV v10636=f_origins(v10628, v10629, v10633, v10634, v10635); (void)v10636;
x_out=v10636;
const BV v10637=x_c; (void)v10637;
const BV v10638=x_arm; (void)v10638;
const BV v10639=f_sibling(v10637, v10638); (void)v10639;
x_arm=v10639;
}
}else{
const BV v10640=x_kind; (void)v10640;
const BV v10641=bt("CallExpr"); (void)v10641;
const BV v10642=bb(b_cmp(v10640,v10641)==0); (void)v10642;
BV v10643=v10642;
if(v10642.i){
const BV v10644=x_c; (void)v10644;
const BV v10645=x_n; (void)v10645;
const BV v10646=f_inferred(v10644, v10645); (void)v10646;
const BV v10647=f_isRef(v10646); (void)v10647;
v10643=v10647;}
const BV v10648=v10643; (void)v10648;
if(v10648.i){
const BV v10649=x_c; (void)v10649;
const BV v10650=x_b; (void)v10650;
const BV v10651=b_num("0"); (void)v10651;
const BV v10652=f_child(v10649, v10650, v10651); (void)v10652;
BV x_arg=v10652; (void)x_arg;
for(;;){
const BV v10653=x_arg; (void)v10653;
const BV v10654=b_num("0"); (void)v10654;
const BV v10655=bb(b_cmp(v10653,v10654)!=0); (void)v10655;
if(!v10655.i)break;
const BV v10656=x_c; (void)v10656;
const BV v10657=x_l; (void)v10657;
const BV v10658=x_arg; (void)v10658;
const BV v10659=x_out; (void)v10659;
const BV v10660=x_force; (void)v10660;
BV v10661=v10660;
if(!v10660.i){
const BV v10662=x_c; (void)v10662;
const BV v10663=x_n; (void)v10663;
const BV v10664=f_inferred(v10662, v10663); (void)v10664;
const BV v10665=f_baseType(v10664); (void)v10665;
const BV v10666=bt("MutRef"); (void)v10666;
const BV v10667=bb(b_cmp(v10665,v10666)==0); (void)v10667;
v10661=v10667;}
const BV v10668=v10661; (void)v10668;
const BV v10669=f_origins(v10656, v10657, v10658, v10659, v10668); (void)v10669;
x_out=v10669;
const BV v10670=x_c; (void)v10670;
const BV v10671=x_arg; (void)v10671;
const BV v10672=f_sibling(v10670, v10671); (void)v10672;
x_arg=v10672;
}
}
}
}
}
const BV v10673=x_out; (void)v10673;
return v10673;
return bi(0);}
BV f_loanFilter(BV x_c, BV x_l, BV x_removeName, BV x_prefix, BV x_point){
(void)x_c;
(void)x_l;
(void)x_removeName;
(void)x_prefix;
(void)x_point;
const BV v10674=x_l; (void)v10674;
BV x_out=v10674; (void)x_out;
const BV v10675=b_num("0"); (void)v10675;
x_out=b_with(x_out,0,v10675);
const BV v10676=x_l; (void)v10676;
const BV v10677=b_field(v10676,0); (void)v10677;
BV x_i=v10677; (void)x_i;
for(;;){
const BV v10678=x_i; (void)v10678;
const BV v10679=b_num("0"); (void)v10679;
const BV v10680=bb(b_cmp(v10678,v10679)!=0); (void)v10680;
if(!v10680.i)break;
const BV v10681=x_l; (void)v10681;
const BV v10682=b_field(v10681,2); (void)v10682;
const BV v10683=x_i; (void)v10683;
const BV v10684=b_at(v10682,v10683); (void)v10684;
BV x_name=v10684; (void)x_name;
const BV v10685=x_name; (void)v10685;
const BV v10686=x_removeName; (void)v10686;
const BV v10687=bb(b_cmp(v10685,v10686)!=0); (void)v10687;
BV v10688=v10687;
if(v10687.i){
const BV v10689=x_point; (void)v10689;
const BV v10690=b_num("0"); (void)v10690;
const BV v10691=bb(b_cmp(v10689,v10690)==0); (void)v10691;
BV v10692=v10691;
if(!v10691.i){
const BV v10693=x_c; (void)v10693;
const BV v10694=x_prefix; (void)v10694;
const BV v10695=x_name; (void)v10695;
const BV v10696=b_concat(v10694,v10695); (void)v10696;
const BV v10697=f_number(v10693, v10696); (void)v10697;
const BV v10698=x_point; (void)v10698;
const BV v10699=bb(b_cmp(v10697,v10698)>=0); (void)v10699;
v10692=v10699;}
const BV v10700=v10692; (void)v10700;
v10688=v10700;}
const BV v10701=v10688; (void)v10701;
if(v10701.i){
const BV v10702=x_out; (void)v10702;
const BV v10703=x_name; (void)v10703;
const BV v10704=x_l; (void)v10704;
const BV v10705=b_field(v10704,3); (void)v10705;
const BV v10706=x_i; (void)v10706;
const BV v10707=b_at(v10705,v10706); (void)v10707;
const BV v10708=x_l; (void)v10708;
const BV v10709=b_field(v10708,4); (void)v10709;
const BV v10710=x_i; (void)v10710;
const BV v10711=b_at(v10709,v10710); (void)v10711;
const BV v10712=x_l; (void)v10712;
const BV v10713=b_field(v10712,5); (void)v10713;
const BV v10714=x_i; (void)v10714;
const BV v10715=b_at(v10713,v10714); (void)v10715;
const BV v10716=f_loanAdd(v10702, v10703, v10707, v10711, v10715); (void)v10716;
x_out=v10716;
}
const BV v10717=x_l; (void)v10717;
const BV v10718=b_field(v10717,1); (void)v10718;
const BV v10719=x_i; (void)v10719;
const BV v10720=b_at(v10718,v10719); (void)v10720;
x_i=v10720;
}
const BV v10721=x_out; (void)v10721;
return v10721;
return bi(0);}
BV f_registerLoans(BV x_c, BV x_l, BV x_list, BV x_name, BV x_replace, BV x_sequential){
(void)x_c;
(void)x_l;
(void)x_list;
(void)x_name;
(void)x_replace;
(void)x_sequential;
const BV v10722=x_list; (void)v10722;
const BV v10723=b_field(v10722,0); (void)v10723;
const BV v10724=b_num("0"); (void)v10724;
const BV v10725=bb(b_cmp(v10723,v10724)==0); (void)v10725;
if(v10725.i){
const BV v10726=x_l; (void)v10726;
return v10726;
}
const BV v10727=x_l; (void)v10727;
BV x_out=v10727; (void)x_out;
const BV v10728=x_replace; (void)v10728;
if(v10728.i){
const BV v10729=x_c; (void)v10729;
const BV v10730=x_l; (void)v10730;
const BV v10731=x_name; (void)v10731;
const BV v10732=bt(""); (void)v10732;
const BV v10733=b_num("0"); (void)v10733;
const BV v10734=f_loanFilter(v10729, v10730, v10731, v10732, v10733); (void)v10734;
x_out=v10734;
}
const BV v10735=x_out; (void)v10735;
BV x_prior=v10735; (void)x_prior;
const BV v10736=x_list; (void)v10736;
const BV v10737=b_field(v10736,0); (void)v10737;
BV x_i=v10737; (void)x_i;
for(;;){
const BV v10738=x_i; (void)v10738;
const BV v10739=b_num("0"); (void)v10739;
const BV v10740=bb(b_cmp(v10738,v10739)!=0); (void)v10740;
if(!v10740.i)break;
const BV v10741=bt("shared"); (void)v10741;
BV x_mode=v10741; (void)x_mode;
const BV v10742=x_list; (void)v10742;
const BV v10743=b_field(v10742,5); (void)v10743;
const BV v10744=x_i; (void)v10744;
const BV v10745=b_at(v10743,v10744); (void)v10745;
if(v10745.i){
const BV v10746=bt("exclusive"); (void)v10746;
x_mode=v10746;
}
const BV v10747=x_c; (void)v10747;
const BV v10748=x_prior; (void)v10748;
const BV v10749=x_list; (void)v10749;
const BV v10750=b_field(v10749,3); (void)v10750;
const BV v10751=x_i; (void)v10751;
const BV v10752=b_at(v10750,v10751); (void)v10752;
const BV v10753=x_list; (void)v10753;
const BV v10754=b_field(v10753,4); (void)v10754;
const BV v10755=x_i; (void)v10755;
const BV v10756=b_at(v10754,v10755); (void)v10756;
const BV v10757=x_mode; (void)v10757;
const BV v10758=f_loanAccess(v10747, v10748, v10752, v10756, v10757); (void)v10758;
const BV v10759=x_out; (void)v10759;
const BV v10760=x_name; (void)v10760;
const BV v10761=x_list; (void)v10761;
const BV v10762=b_field(v10761,3); (void)v10762;
const BV v10763=x_i; (void)v10763;
const BV v10764=b_at(v10762,v10763); (void)v10764;
const BV v10765=x_list; (void)v10765;
const BV v10766=b_field(v10765,4); (void)v10766;
const BV v10767=x_i; (void)v10767;
const BV v10768=b_at(v10766,v10767); (void)v10768;
const BV v10769=x_list; (void)v10769;
const BV v10770=b_field(v10769,5); (void)v10770;
const BV v10771=x_i; (void)v10771;
const BV v10772=b_at(v10770,v10771); (void)v10772;
const BV v10773=f_loanAdd(v10759, v10760, v10764, v10768, v10772); (void)v10773;
x_out=v10773;
const BV v10774=x_sequential; (void)v10774;
if(v10774.i){
const BV v10775=x_out; (void)v10775;
x_prior=v10775;
}
const BV v10776=x_list; (void)v10776;
const BV v10777=b_field(v10776,1); (void)v10777;
const BV v10778=x_i; (void)v10778;
const BV v10779=b_at(v10777,v10778); (void)v10779;
x_i=v10779;
}
const BV v10780=x_out; (void)v10780;
return v10780;
return bi(0);}
BV f_escapeLoan(BV x_c, BV x_l, BV x_owner){
(void)x_c;
(void)x_l;
(void)x_owner;
const BV v10781=x_owner; (void)v10781;
const BV v10782=bt(""); (void)v10782;
const BV v10783=bb(b_cmp(v10781,v10782)==0); (void)v10783;
BV v10784=v10783;
if(!v10783.i){
const BV v10785=x_owner; (void)v10785;
const BV v10786=b_num("0"); (void)v10786;
const BV v10787=b_text_byte_at(v10785, v10786); (void)v10787;
const BV v10788=b_num("35"); (void)v10788;
const BV v10789=bb(b_cmp(v10787,v10788)==0); (void)v10789;
v10784=v10789;}
const BV v10790=v10784; (void)v10790;
if(v10790.i){
const BV v10791=x_c; (void)v10791;
const BV v10792=bt("cannot return reference to temporary value"); (void)v10792;
const BV v10793=f_reject(v10791, v10792); (void)v10793;
}else{
const BV v10794=x_c; (void)v10794;
const BV v10795=b_field(v10794,2); (void)v10795;
const BV v10796=bt("param"); (void)v10796;
const BV v10797=x_l; (void)v10797;
const BV v10798=b_field(v10797,6); (void)v10798;
const BV v10799=b_int_to_text(v10798); (void)v10799;
const BV v10800=b_concat(v10796,v10799); (void)v10800;
const BV v10801=bt(":"); (void)v10801;
const BV v10802=b_concat(v10800,v10801); (void)v10802;
const BV v10803=x_owner; (void)v10803;
const BV v10804=b_concat(v10802,v10803); (void)v10804;
const BV v10805=b_map_contains(v10795, v10804); (void)v10805;
const BV v10806=bb(!v10805.i); (void)v10806;
if(v10806.i){
const BV v10807=x_c; (void)v10807;
const BV v10808=bt("cannot return reference to local variable "); (void)v10808;
const BV v10809=x_owner; (void)v10809;
const BV v10810=b_concat(v10808,v10809); (void)v10810;
const BV v10811=f_reject(v10807, v10810); (void)v10811;
}
}
return bi(0);}
BV f_loanExpr(BV x_c, BV x_l, BV x_n, BV x_allow, BV x_escape){
(void)x_c;
(void)x_l;
(void)x_n;
(void)x_allow;
(void)x_escape;
const BV v10812=x_c; (void)v10812;
const BV v10813=b_field(v10812,0); (void)v10813;
const BV v10814=x_n; (void)v10814;
const BV v10815=b_at(v10813,v10814); (void)v10815;
const BV v10816=bt("("); (void)v10816;
const BV v10817=bb(b_cmp(v10815,v10816)!=0); (void)v10817;
BV v10818=v10817;
if(!v10817.i){
const BV v10819=x_c; (void)v10819;
const BV v10820=b_field(v10819,3); (void)v10820;
const BV v10821=bt("!"); (void)v10821;
const BV v10822=b_at(v10820,v10821); (void)v10822;
const BV v10823=bt(""); (void)v10823;
const BV v10824=bb(b_cmp(v10822,v10823)!=0); (void)v10824;
v10818=v10824;}
const BV v10825=v10818; (void)v10825;
if(v10825.i){
return bi(0);
}
const BV v10826=x_c; (void)v10826;
const BV v10827=x_n; (void)v10827;
const BV v10828=f_tag(v10826, v10827); (void)v10828;
BV x_kind=v10828; (void)x_kind;
const BV v10829=x_c; (void)v10829;
const BV v10830=x_n; (void)v10830;
const BV v10831=b_num("1"); (void)v10831;
const BV v10832=f_child(v10829, v10830, v10831); (void)v10832;
BV x_a=v10832; (void)x_a;
const BV v10833=x_c; (void)v10833;
const BV v10834=x_n; (void)v10834;
const BV v10835=b_num("2"); (void)v10835;
const BV v10836=f_child(v10833, v10834, v10835); (void)v10836;
BV x_b=v10836; (void)x_b;
const BV v10837=x_escape; (void)v10837;
if(v10837.i){
const BV v10838=x_kind; (void)v10838;
const BV v10839=bt("DerefExpr"); (void)v10839;
const BV v10840=bb(b_cmp(v10838,v10839)==0); (void)v10840;
BV v10841=v10840;
if(!v10840.i){
const BV v10842=x_kind; (void)v10842;
const BV v10843=bt("CallExpr"); (void)v10843;
const BV v10844=bb(b_cmp(v10842,v10843)==0); (void)v10844;
BV v10845=v10844;
if(v10844.i){
const BV v10846=x_l; (void)v10846;
const BV v10847=b_field(v10846,7); (void)v10847;
const BV v10848=bb(!v10847.i); (void)v10848;
v10845=v10848;}
const BV v10849=v10845; (void)v10849;
v10841=v10849;}
const BV v10850=v10841; (void)v10850;
if(v10850.i){
return bi(0);
}
const BV v10851=x_kind; (void)v10851;
const BV v10852=bt("FieldExpr"); (void)v10852;
const BV v10853=bb(b_cmp(v10851,v10852)==0); (void)v10853;
BV v10854=v10853;
if(!v10853.i){
const BV v10855=x_kind; (void)v10855;
const BV v10856=bt("IndexExpr"); (void)v10856;
const BV v10857=bb(b_cmp(v10855,v10856)==0); (void)v10857;
v10854=v10857;}
const BV v10858=v10854; (void)v10858;
BV v10859=v10858;
if(v10858.i){
const BV v10860=x_l; (void)v10860;
const BV v10861=b_field(v10860,7); (void)v10861;
const BV v10862=bb(!v10861.i); (void)v10862;
v10859=v10862;}
const BV v10863=v10859; (void)v10863;
BV v10864=v10863;
if(v10863.i){
const BV v10865=x_c; (void)v10865;
const BV v10866=x_n; (void)v10866;
const BV v10867=f_inferred(v10865, v10866); (void)v10867;
const BV v10868=f_isRef(v10867); (void)v10868;
const BV v10869=bb(!v10868.i); (void)v10869;
v10864=v10869;}
const BV v10870=v10864; (void)v10870;
if(v10870.i){
return bi(0);
}
const BV v10871=x_kind; (void)v10871;
const BV v10872=bt("BorrowExpr"); (void)v10872;
const BV v10873=bb(b_cmp(v10871,v10872)==0); (void)v10873;
if(v10873.i){
const BV v10874=x_c; (void)v10874;
const BV v10875=x_l; (void)v10875;
const BV v10876=x_a; (void)v10876;
const BV v10877=bb(0); (void)v10877;
const BV v10878=f_placeOf(v10874, v10875, v10876, v10877); (void)v10878;
BV x_p=v10878; (void)x_p;
const BV v10879=x_c; (void)v10879;
const BV v10880=x_l; (void)v10880;
const BV v10881=x_p; (void)v10881;
const BV v10882=b_field(v10881,0); (void)v10882;
const BV v10883=f_escapeLoan(v10879, v10880, v10882); (void)v10883;
return bi(0);
}
const BV v10884=x_kind; (void)v10884;
const BV v10885=bt("NameExpr"); (void)v10885;
const BV v10886=bb(b_cmp(v10884,v10885)==0); (void)v10886;
if(v10886.i){
const BV v10887=x_l; (void)v10887;
const BV v10888=b_field(v10887,0); (void)v10888;
BV x_i=v10888; (void)x_i;
for(;;){
const BV v10889=x_i; (void)v10889;
const BV v10890=b_num("0"); (void)v10890;
const BV v10891=bb(b_cmp(v10889,v10890)!=0); (void)v10891;
if(!v10891.i)break;
const BV v10892=x_l; (void)v10892;
const BV v10893=b_field(v10892,2); (void)v10893;
const BV v10894=x_i; (void)v10894;
const BV v10895=b_at(v10893,v10894); (void)v10895;
const BV v10896=x_c; (void)v10896;
const BV v10897=b_field(v10896,0); (void)v10897;
const BV v10898=x_a; (void)v10898;
const BV v10899=b_at(v10897,v10898); (void)v10899;
const BV v10900=bb(b_cmp(v10895,v10899)==0); (void)v10900;
if(v10900.i){
const BV v10901=x_c; (void)v10901;
const BV v10902=x_l; (void)v10902;
const BV v10903=x_l; (void)v10903;
const BV v10904=b_field(v10903,3); (void)v10904;
const BV v10905=x_i; (void)v10905;
const BV v10906=b_at(v10904,v10905); (void)v10906;
const BV v10907=f_escapeLoan(v10901, v10902, v10906); (void)v10907;
}
const BV v10908=x_l; (void)v10908;
const BV v10909=b_field(v10908,1); (void)v10909;
const BV v10910=x_i; (void)v10910;
const BV v10911=b_at(v10909,v10910); (void)v10911;
x_i=v10911;
}
return bi(0);
}
}else{
const BV v10912=x_kind; (void)v10912;
const BV v10913=bt("NameExpr"); (void)v10913;
const BV v10914=bb(b_cmp(v10912,v10913)==0); (void)v10914;
if(v10914.i){
const BV v10915=x_c; (void)v10915;
const BV v10916=x_l; (void)v10916;
const BV v10917=x_c; (void)v10917;
const BV v10918=b_field(v10917,0); (void)v10918;
const BV v10919=x_a; (void)v10919;
const BV v10920=b_at(v10918,v10919); (void)v10920;
const BV v10921=bt(""); (void)v10921;
const BV v10922=bt("read"); (void)v10922;
const BV v10923=f_loanAccess(v10915, v10916, v10920, v10921, v10922); (void)v10923;
return bi(0);
}
const BV v10924=x_kind; (void)v10924;
const BV v10925=bt("BorrowExpr"); (void)v10925;
const BV v10926=bb(b_cmp(v10924,v10925)==0); (void)v10926;
BV v10927=v10926;
if(v10926.i){
const BV v10928=x_allow; (void)v10928;
v10927=v10928;}
const BV v10929=v10927; (void)v10929;
if(v10929.i){
return bi(0);
}
const BV v10930=x_kind; (void)v10930;
const BV v10931=bt("DerefExpr"); (void)v10931;
const BV v10932=bb(b_cmp(v10930,v10931)==0); (void)v10932;
BV v10933=v10932;
if(!v10932.i){
const BV v10934=x_kind; (void)v10934;
const BV v10935=bt("FieldExpr"); (void)v10935;
const BV v10936=bb(b_cmp(v10934,v10935)==0); (void)v10936;
v10933=v10936;}
const BV v10937=v10933; (void)v10937;
if(v10937.i){
const BV v10938=x_c; (void)v10938;
const BV v10939=x_a; (void)v10939;
const BV v10940=f_tag(v10938, v10939); (void)v10940;
const BV v10941=bt("NameExpr"); (void)v10941;
const BV v10942=bb(b_cmp(v10940,v10941)==0); (void)v10942;
BV v10943=v10942;
if(v10942.i){
const BV v10944=x_l; (void)v10944;
const BV v10945=x_c; (void)v10945;
const BV v10946=x_a; (void)v10946;
const BV v10947=b_num("1"); (void)v10947;
const BV v10948=f_atom(v10945, v10946, v10947); (void)v10948;
const BV v10949=f_loanFind(v10944, v10948); (void)v10949;
const BV v10950=b_num("0"); (void)v10950;
const BV v10951=bb(b_cmp(v10949,v10950)!=0); (void)v10951;
v10943=v10951;}
const BV v10952=v10943; (void)v10952;
if(v10952.i){
return bi(0);
}
const BV v10953=x_kind; (void)v10953;
const BV v10954=bt("FieldExpr"); (void)v10954;
const BV v10955=bb(b_cmp(v10953,v10954)==0); (void)v10955;
if(v10955.i){
const BV v10956=x_c; (void)v10956;
const BV v10957=x_l; (void)v10957;
const BV v10958=x_n; (void)v10958;
const BV v10959=bb(1); (void)v10959;
const BV v10960=f_placeOf(v10956, v10957, v10958, v10959); (void)v10960;
BV x_p=v10960; (void)x_p;
const BV v10961=x_p; (void)v10961;
const BV v10962=b_field(v10961,0); (void)v10962;
const BV v10963=bt(""); (void)v10963;
const BV v10964=bb(b_cmp(v10962,v10963)!=0); (void)v10964;
if(v10964.i){
const BV v10965=x_c; (void)v10965;
const BV v10966=x_l; (void)v10966;
const BV v10967=x_p; (void)v10967;
const BV v10968=b_field(v10967,0); (void)v10968;
const BV v10969=x_p; (void)v10969;
const BV v10970=b_field(v10969,1); (void)v10970;
const BV v10971=bt("read"); (void)v10971;
const BV v10972=f_loanAccess(v10965, v10966, v10968, v10970, v10971); (void)v10972;
return bi(0);
}
}
}
const BV v10973=x_kind; (void)v10973;
const BV v10974=bt("CallExpr"); (void)v10974;
const BV v10975=bb(b_cmp(v10973,v10974)==0); (void)v10975;
if(v10975.i){
const BV v10976=x_c; (void)v10976;
const BV v10977=x_a; (void)v10977;
const BV v10978=f_tag(v10976, v10977); (void)v10978;
const BV v10979=bt("NameExpr"); (void)v10979;
const BV v10980=bb(b_cmp(v10978,v10979)!=0); (void)v10980;
BV v10981=v10980;
if(v10980.i){
const BV v10982=x_c; (void)v10982;
const BV v10983=x_a; (void)v10983;
const BV v10984=f_tag(v10982, v10983); (void)v10984;
const BV v10985=bt("FieldExpr"); (void)v10985;
const BV v10986=bb(b_cmp(v10984,v10985)!=0); (void)v10986;
v10981=v10986;}
const BV v10987=v10981; (void)v10987;
if(v10987.i){
const BV v10988=x_c; (void)v10988;
const BV v10989=x_l; (void)v10989;
const BV v10990=x_a; (void)v10990;
const BV v10991=bb(0); (void)v10991;
const BV v10992=bb(0); (void)v10992;
const BV v10993=f_loanExpr(v10988, v10989, v10990, v10991, v10992); (void)v10993;
}
const BV v10994=x_l; (void)v10994;
BV x_temp=v10994; (void)x_temp;
const BV v10995=x_c; (void)v10995;
const BV v10996=x_b; (void)v10996;
const BV v10997=b_num("0"); (void)v10997;
const BV v10998=f_child(v10995, v10996, v10997); (void)v10998;
BV x_arg=v10998; (void)x_arg;
for(;;){
const BV v10999=x_arg; (void)v10999;
const BV v11000=b_num("0"); (void)v11000;
const BV v11001=bb(b_cmp(v10999,v11000)!=0); (void)v11001;
if(!v11001.i)break;
const BV v11002=x_l; (void)v11002;
BV x_empty=v11002; (void)x_empty;
const BV v11003=b_num("0"); (void)v11003;
x_empty=b_with(x_empty,0,v11003);
const BV v11004=x_c; (void)v11004;
const BV v11005=x_l; (void)v11005;
const BV v11006=x_arg; (void)v11006;
const BV v11007=x_empty; (void)v11007;
const BV v11008=bb(0); (void)v11008;
const BV v11009=f_origins(v11004, v11005, v11006, v11007, v11008); (void)v11009;
BV x_list=v11009; (void)x_list;
const BV v11010=x_c; (void)v11010;
const BV v11011=x_temp; (void)v11011;
const BV v11012=x_arg; (void)v11012;
const BV v11013=x_list; (void)v11013;
const BV v11014=b_field(v11013,0); (void)v11014;
const BV v11015=b_num("0"); (void)v11015;
const BV v11016=bb(b_cmp(v11014,v11015)!=0); (void)v11016;
const BV v11017=bb(0); (void)v11017;
const BV v11018=f_loanExpr(v11010, v11011, v11012, v11016, v11017); (void)v11018;
const BV v11019=x_c; (void)v11019;
const BV v11020=x_temp; (void)v11020;
const BV v11021=x_list; (void)v11021;
const BV v11022=bt("#arg"); (void)v11022;
const BV v11023=bb(0); (void)v11023;
const BV v11024=bb(1); (void)v11024;
const BV v11025=f_registerLoans(v11019, v11020, v11021, v11022, v11023, v11024); (void)v11025;
x_temp=v11025;
const BV v11026=x_c; (void)v11026;
const BV v11027=x_arg; (void)v11027;
const BV v11028=f_sibling(v11026, v11027); (void)v11028;
x_arg=v11028;
}
const BV v11029=x_c; (void)v11029;
const BV v11030=x_b; (void)v11030;
const BV v11031=b_num("1"); (void)v11031;
const BV v11032=f_child(v11029, v11030, v11031); (void)v11032;
BV x_value=v11032; (void)x_value;
const BV v11033=x_c; (void)v11033;
const BV v11034=x_a; (void)v11034;
const BV v11035=f_tag(v11033, v11034); (void)v11035;
const BV v11036=bt("NameExpr"); (void)v11036;
const BV v11037=bb(b_cmp(v11035,v11036)==0); (void)v11037;
BV v11038=v11037;
if(v11037.i){
const BV v11039=x_c; (void)v11039;
const BV v11040=x_a; (void)v11040;
const BV v11041=b_num("1"); (void)v11041;
const BV v11042=f_atom(v11039, v11040, v11041); (void)v11042;
const BV v11043=bt("send"); (void)v11043;
const BV v11044=bb(b_cmp(v11042,v11043)==0); (void)v11044;
v11038=v11044;}
const BV v11045=v11038; (void)v11045;
BV v11046=v11045;
if(v11045.i){
const BV v11047=x_c; (void)v11047;
const BV v11048=x_value; (void)v11048;
const BV v11049=f_tag(v11047, v11048); (void)v11049;
const BV v11050=bt("NameExpr"); (void)v11050;
const BV v11051=bb(b_cmp(v11049,v11050)==0); (void)v11051;
v11046=v11051;}
const BV v11052=v11046; (void)v11052;
if(v11052.i){
const BV v11053=x_c; (void)v11053;
const BV v11054=x_temp; (void)v11054;
const BV v11055=x_c; (void)v11055;
const BV v11056=x_value; (void)v11056;
const BV v11057=b_num("1"); (void)v11057;
const BV v11058=f_atom(v11055, v11056, v11057); (void)v11058;
const BV v11059=bt(""); (void)v11059;
const BV v11060=bt("move"); (void)v11060;
const BV v11061=f_loanAccess(v11053, v11054, v11058, v11059, v11060); (void)v11061;
}
return bi(0);
}
const BV v11062=x_kind; (void)v11062;
const BV v11063=bt("IfExpr"); (void)v11063;
const BV v11064=bb(b_cmp(v11062,v11063)==0); (void)v11064;
BV v11065=v11064;
if(!v11064.i){
const BV v11066=x_kind; (void)v11066;
const BV v11067=bt("MatchExpr"); (void)v11067;
const BV v11068=bb(b_cmp(v11066,v11067)==0); (void)v11068;
v11065=v11068;}
const BV v11069=v11065; (void)v11069;
if(v11069.i){
const BV v11070=x_c; (void)v11070;
const BV v11071=x_l; (void)v11071;
const BV v11072=x_a; (void)v11072;
const BV v11073=bb(0); (void)v11073;
const BV v11074=bb(0); (void)v11074;
const BV v11075=f_loanExpr(v11070, v11071, v11072, v11073, v11074); (void)v11075;
const BV v11076=x_kind; (void)v11076;
const BV v11077=bt("IfExpr"); (void)v11077;
const BV v11078=bb(b_cmp(v11076,v11077)==0); (void)v11078;
if(v11078.i){
const BV v11079=x_c; (void)v11079;
const BV v11080=x_l; (void)v11080;
const BV v11081=x_b; (void)v11081;
const BV v11082=x_allow; (void)v11082;
const BV v11083=bb(0); (void)v11083;
const BV v11084=f_loanExpr(v11079, v11080, v11081, v11082, v11083); (void)v11084;
const BV v11085=x_c; (void)v11085;
const BV v11086=x_l; (void)v11086;
const BV v11087=x_c; (void)v11087;
const BV v11088=x_n; (void)v11088;
const BV v11089=b_num("3"); (void)v11089;
const BV v11090=f_child(v11087, v11088, v11089); (void)v11090;
const BV v11091=x_allow; (void)v11091;
const BV v11092=bb(0); (void)v11092;
const BV v11093=f_loanExpr(v11085, v11086, v11090, v11091, v11092); (void)v11093;
}else{
const BV v11094=x_c; (void)v11094;
const BV v11095=x_b; (void)v11095;
const BV v11096=b_num("0"); (void)v11096;
const BV v11097=f_child(v11094, v11095, v11096); (void)v11097;
BV x_arm=v11097; (void)x_arm;
for(;;){
const BV v11098=x_arm; (void)v11098;
const BV v11099=b_num("0"); (void)v11099;
const BV v11100=bb(b_cmp(v11098,v11099)!=0); (void)v11100;
if(!v11100.i)break;
const BV v11101=x_c; (void)v11101;
const BV v11102=x_l; (void)v11102;
const BV v11103=x_c; (void)v11103;
const BV v11104=x_arm; (void)v11104;
const BV v11105=b_num("2"); (void)v11105;
const BV v11106=f_child(v11103, v11104, v11105); (void)v11106;
const BV v11107=x_allow; (void)v11107;
const BV v11108=bb(0); (void)v11108;
const BV v11109=f_loanExpr(v11101, v11102, v11106, v11107, v11108); (void)v11109;
const BV v11110=x_c; (void)v11110;
const BV v11111=x_arm; (void)v11111;
const BV v11112=f_sibling(v11110, v11111); (void)v11112;
x_arm=v11112;
}
}
return bi(0);
}
}
const BV v11113=x_c; (void)v11113;
const BV v11114=x_n; (void)v11114;
const BV v11115=b_num("0"); (void)v11115;
const BV v11116=f_child(v11113, v11114, v11115); (void)v11116;
BV x_k=v11116; (void)x_k;
for(;;){
const BV v11117=x_k; (void)v11117;
const BV v11118=b_num("0"); (void)v11118;
const BV v11119=bb(b_cmp(v11117,v11118)!=0); (void)v11119;
if(!v11119.i)break;
const BV v11120=x_c; (void)v11120;
const BV v11121=x_l; (void)v11121;
const BV v11122=x_k; (void)v11122;
const BV v11123=bb(0); (void)v11123;
const BV v11124=x_escape; (void)v11124;
const BV v11125=f_loanExpr(v11120, v11121, v11122, v11123, v11124); (void)v11125;
const BV v11126=x_c; (void)v11126;
const BV v11127=x_k; (void)v11127;
const BV v11128=f_sibling(v11126, v11127); (void)v11128;
x_k=v11128;
}
return bi(0);}
BV f_loanStatement(BV x_c, BV x_l, BV x_n){
(void)x_c;
(void)x_l;
(void)x_n;
const BV v11129=x_c; (void)v11129;
const BV v11130=x_n; (void)v11130;
const BV v11131=f_tag(v11129, v11130); (void)v11131;
BV x_kind=v11131; (void)x_kind;
const BV v11132=x_c; (void)v11132;
const BV v11133=x_n; (void)v11133;
const BV v11134=b_num("1"); (void)v11134;
const BV v11135=f_child(v11132, v11133, v11134); (void)v11135;
BV x_a=v11135; (void)x_a;
const BV v11136=x_c; (void)v11136;
const BV v11137=x_n; (void)v11137;
const BV v11138=b_num("2"); (void)v11138;
const BV v11139=f_child(v11136, v11137, v11138); (void)v11139;
BV x_b=v11139; (void)x_b;
const BV v11140=x_c; (void)v11140;
const BV v11141=x_n; (void)v11141;
const BV v11142=b_num("3"); (void)v11142;
const BV v11143=f_child(v11140, v11141, v11142); (void)v11143;
BV x_d=v11143; (void)x_d;
const BV v11144=x_kind; (void)v11144;
const BV v11145=bt("ParallelForStmt"); (void)v11145;
const BV v11146=bb(b_cmp(v11144,v11145)==0); (void)v11146;
if(v11146.i){
const BV v11147=x_c; (void)v11147;
const BV v11148=x_l; (void)v11148;
const BV v11149=x_b; (void)v11149;
const BV v11150=f_loanStatement(v11147, v11148, v11149); (void)v11150;
return v11150;
}
const BV v11151=x_kind; (void)v11151;
const BV v11152=bt("LetStmt"); (void)v11152;
const BV v11153=bb(b_cmp(v11151,v11152)==0); (void)v11153;
BV v11154=v11153;
if(!v11153.i){
const BV v11155=x_kind; (void)v11155;
const BV v11156=bt("AssignStmt"); (void)v11156;
const BV v11157=bb(b_cmp(v11155,v11156)==0); (void)v11157;
v11154=v11157;}
const BV v11158=v11154; (void)v11158;
if(v11158.i){
const BV v11159=x_d; (void)v11159;
BV x_value=v11159; (void)x_value;
const BV v11160=x_kind; (void)v11160;
const BV v11161=bt("AssignStmt"); (void)v11161;
const BV v11162=bb(b_cmp(v11160,v11161)==0); (void)v11162;
BV x_replace=v11162; (void)x_replace;
const BV v11163=x_replace; (void)v11163;
if(v11163.i){
const BV v11164=x_c; (void)v11164;
const BV v11165=x_l; (void)v11165;
const BV v11166=x_c; (void)v11166;
const BV v11167=b_field(v11166,0); (void)v11167;
const BV v11168=x_a; (void)v11168;
const BV v11169=b_at(v11167,v11168); (void)v11169;
const BV v11170=bt(""); (void)v11170;
const BV v11171=bt("write"); (void)v11171;
const BV v11172=f_loanAccess(v11164, v11165, v11169, v11170, v11171); (void)v11172;
const BV v11173=x_b; (void)v11173;
x_value=v11173;
}
const BV v11174=x_c; (void)v11174;
const BV v11175=x_l; (void)v11175;
const BV v11176=x_value; (void)v11176;
const BV v11177=x_replace; (void)v11177;
const BV v11178=bb(!v11177.i); (void)v11178;
BV v11179=v11178;
if(!v11178.i){
const BV v11180=x_c; (void)v11180;
const BV v11181=x_value; (void)v11181;
const BV v11182=f_tag(v11180, v11181); (void)v11182;
const BV v11183=bt("BorrowExpr"); (void)v11183;
const BV v11184=bb(b_cmp(v11182,v11183)==0); (void)v11184;
v11179=v11184;}
const BV v11185=v11179; (void)v11185;
const BV v11186=bb(0); (void)v11186;
const BV v11187=f_loanExpr(v11174, v11175, v11176, v11185, v11186); (void)v11187;
const BV v11188=x_l; (void)v11188;
BV x_empty=v11188; (void)x_empty;
const BV v11189=b_num("0"); (void)v11189;
x_empty=b_with(x_empty,0,v11189);
const BV v11190=x_c; (void)v11190;
const BV v11191=x_l; (void)v11191;
const BV v11192=x_c; (void)v11192;
const BV v11193=x_l; (void)v11193;
const BV v11194=x_value; (void)v11194;
const BV v11195=x_empty; (void)v11195;
const BV v11196=bb(0); (void)v11196;
const BV v11197=f_origins(v11192, v11193, v11194, v11195, v11196); (void)v11197;
const BV v11198=x_c; (void)v11198;
const BV v11199=b_field(v11198,0); (void)v11199;
const BV v11200=x_a; (void)v11200;
const BV v11201=b_at(v11199,v11200); (void)v11201;
const BV v11202=x_replace; (void)v11202;
const BV v11203=bb(0); (void)v11203;
const BV v11204=f_registerLoans(v11190, v11191, v11197, v11201, v11202, v11203); (void)v11204;
return v11204;
}
const BV v11205=x_kind; (void)v11205;
const BV v11206=bt("ReturnStmt"); (void)v11206;
const BV v11207=bb(b_cmp(v11205,v11206)==0); (void)v11207;
if(v11207.i){
const BV v11208=x_c; (void)v11208;
const BV v11209=x_l; (void)v11209;
const BV v11210=x_a; (void)v11210;
const BV v11211=bb(0); (void)v11211;
const BV v11212=bb(1); (void)v11212;
const BV v11213=f_loanExpr(v11208, v11209, v11210, v11211, v11212); (void)v11213;
}
const BV v11214=x_kind; (void)v11214;
const BV v11215=bt("ReturnStmt"); (void)v11215;
const BV v11216=bb(b_cmp(v11214,v11215)==0); (void)v11216;
BV v11217=v11216;
if(!v11216.i){
const BV v11218=x_kind; (void)v11218;
const BV v11219=bt("ExprStmt"); (void)v11219;
const BV v11220=bb(b_cmp(v11218,v11219)==0); (void)v11220;
v11217=v11220;}
const BV v11221=v11217; (void)v11221;
if(v11221.i){
const BV v11222=x_c; (void)v11222;
const BV v11223=x_l; (void)v11223;
const BV v11224=x_a; (void)v11224;
const BV v11225=bb(0); (void)v11225;
const BV v11226=bb(0); (void)v11226;
const BV v11227=f_loanExpr(v11222, v11223, v11224, v11225, v11226); (void)v11227;
}
const BV v11228=x_kind; (void)v11228;
const BV v11229=bt("DerefAssignStmt"); (void)v11229;
const BV v11230=bb(b_cmp(v11228,v11229)==0); (void)v11230;
if(v11230.i){
const BV v11231=x_c; (void)v11231;
const BV v11232=x_l; (void)v11232;
const BV v11233=x_a; (void)v11233;
const BV v11234=bb(0); (void)v11234;
const BV v11235=bb(0); (void)v11235;
const BV v11236=f_loanExpr(v11231, v11232, v11233, v11234, v11235); (void)v11236;
const BV v11237=x_c; (void)v11237;
const BV v11238=x_a; (void)v11238;
const BV v11239=f_tag(v11237, v11238); (void)v11239;
const BV v11240=bt("NameExpr"); (void)v11240;
const BV v11241=bb(b_cmp(v11239,v11240)==0); (void)v11241;
if(v11241.i){
const BV v11242=x_l; (void)v11242;
const BV v11243=b_field(v11242,0); (void)v11243;
BV x_i=v11243; (void)x_i;
for(;;){
const BV v11244=x_i; (void)v11244;
const BV v11245=b_num("0"); (void)v11245;
const BV v11246=bb(b_cmp(v11244,v11245)!=0); (void)v11246;
if(!v11246.i)break;
const BV v11247=x_l; (void)v11247;
const BV v11248=b_field(v11247,2); (void)v11248;
const BV v11249=x_i; (void)v11249;
const BV v11250=b_at(v11248,v11249); (void)v11250;
const BV v11251=x_c; (void)v11251;
const BV v11252=x_a; (void)v11252;
const BV v11253=b_num("1"); (void)v11253;
const BV v11254=f_atom(v11251, v11252, v11253); (void)v11254;
const BV v11255=bb(b_cmp(v11250,v11254)==0); (void)v11255;
BV v11256=v11255;
if(v11255.i){
const BV v11257=x_l; (void)v11257;
const BV v11258=b_field(v11257,5); (void)v11258;
const BV v11259=x_i; (void)v11259;
const BV v11260=b_at(v11258,v11259); (void)v11260;
const BV v11261=bb(!v11260.i); (void)v11261;
v11256=v11261;}
const BV v11262=v11256; (void)v11262;
if(v11262.i){
const BV v11263=x_c; (void)v11263;
const BV v11264=bt("cannot assign through immutable reference"); (void)v11264;
const BV v11265=f_reject(v11263, v11264); (void)v11265;
}
const BV v11266=x_l; (void)v11266;
const BV v11267=b_field(v11266,1); (void)v11267;
const BV v11268=x_i; (void)v11268;
const BV v11269=b_at(v11267,v11268); (void)v11269;
x_i=v11269;
}
}
const BV v11270=x_c; (void)v11270;
const BV v11271=x_l; (void)v11271;
const BV v11272=x_b; (void)v11272;
const BV v11273=bb(0); (void)v11273;
const BV v11274=bb(0); (void)v11274;
const BV v11275=f_loanExpr(v11270, v11271, v11272, v11273, v11274); (void)v11275;
}
const BV v11276=x_kind; (void)v11276;
const BV v11277=bt("IndexAssignStmt"); (void)v11277;
const BV v11278=bb(b_cmp(v11276,v11277)==0); (void)v11278;
BV v11279=v11278;
if(!v11278.i){
const BV v11280=x_kind; (void)v11280;
const BV v11281=bt("FieldAssignStmt"); (void)v11281;
const BV v11282=bb(b_cmp(v11280,v11281)==0); (void)v11282;
v11279=v11282;}
const BV v11283=v11279; (void)v11283;
if(v11283.i){
const BV v11284=x_kind; (void)v11284;
const BV v11285=bt("IndexAssignStmt"); (void)v11285;
const BV v11286=bb(b_cmp(v11284,v11285)==0); (void)v11286;
if(v11286.i){
const BV v11287=x_c; (void)v11287;
const BV v11288=x_l; (void)v11288;
const BV v11289=x_c; (void)v11289;
const BV v11290=x_a; (void)v11290;
const BV v11291=b_num("2"); (void)v11291;
const BV v11292=f_child(v11289, v11290, v11291); (void)v11292;
const BV v11293=bb(0); (void)v11293;
const BV v11294=bb(0); (void)v11294;
const BV v11295=f_loanExpr(v11287, v11288, v11292, v11293, v11294); (void)v11295;
}
const BV v11296=x_c; (void)v11296;
const BV v11297=x_a; (void)v11297;
const BV v11298=b_num("1"); (void)v11298;
const BV v11299=f_child(v11296, v11297, v11298); (void)v11299;
BV x_obj=v11299; (void)x_obj;
const BV v11300=x_c; (void)v11300;
const BV v11301=x_obj; (void)v11301;
const BV v11302=f_tag(v11300, v11301); (void)v11302;
const BV v11303=bt("DerefExpr"); (void)v11303;
const BV v11304=bb(b_cmp(v11302,v11303)==0); (void)v11304;
if(v11304.i){
const BV v11305=x_c; (void)v11305;
const BV v11306=x_l; (void)v11306;
const BV v11307=x_obj; (void)v11307;
const BV v11308=bb(0); (void)v11308;
const BV v11309=bb(0); (void)v11309;
const BV v11310=f_loanExpr(v11305, v11306, v11307, v11308, v11309); (void)v11310;
}else{
const BV v11311=x_c; (void)v11311;
const BV v11312=x_l; (void)v11312;
const BV v11313=x_a; (void)v11313;
const BV v11314=bb(1); (void)v11314;
const BV v11315=f_placeOf(v11311, v11312, v11313, v11314); (void)v11315;
BV x_p=v11315; (void)x_p;
const BV v11316=x_p; (void)v11316;
const BV v11317=b_field(v11316,0); (void)v11317;
const BV v11318=bt(""); (void)v11318;
const BV v11319=bb(b_cmp(v11317,v11318)!=0); (void)v11319;
if(v11319.i){
const BV v11320=x_c; (void)v11320;
const BV v11321=x_l; (void)v11321;
const BV v11322=x_p; (void)v11322;
const BV v11323=b_field(v11322,0); (void)v11323;
const BV v11324=x_p; (void)v11324;
const BV v11325=b_field(v11324,1); (void)v11325;
const BV v11326=bt("write"); (void)v11326;
const BV v11327=f_loanAccess(v11320, v11321, v11323, v11325, v11326); (void)v11327;
}
}
const BV v11328=x_c; (void)v11328;
const BV v11329=x_l; (void)v11329;
const BV v11330=x_b; (void)v11330;
const BV v11331=bb(0); (void)v11331;
const BV v11332=bb(0); (void)v11332;
const BV v11333=f_loanExpr(v11328, v11329, v11330, v11331, v11332); (void)v11333;
}
const BV v11334=x_kind; (void)v11334;
const BV v11335=bt("WhileStmt"); (void)v11335;
const BV v11336=bb(b_cmp(v11334,v11335)==0); (void)v11336;
BV v11337=v11336;
if(!v11336.i){
const BV v11338=x_kind; (void)v11338;
const BV v11339=bt("IfStmt"); (void)v11339;
const BV v11340=bb(b_cmp(v11338,v11339)==0); (void)v11340;
v11337=v11340;}
const BV v11341=v11337; (void)v11341;
BV v11342=v11341;
if(!v11341.i){
const BV v11343=x_kind; (void)v11343;
const BV v11344=bt("MatchStmt"); (void)v11344;
const BV v11345=bb(b_cmp(v11343,v11344)==0); (void)v11345;
v11342=v11345;}
const BV v11346=v11342; (void)v11346;
if(v11346.i){
const BV v11347=x_c; (void)v11347;
const BV v11348=x_l; (void)v11348;
const BV v11349=x_a; (void)v11349;
const BV v11350=bb(0); (void)v11350;
const BV v11351=bb(0); (void)v11351;
const BV v11352=f_loanExpr(v11347, v11348, v11349, v11350, v11351); (void)v11352;
}
const BV v11353=x_kind; (void)v11353;
const BV v11354=bt("ForStmt"); (void)v11354;
const BV v11355=bb(b_cmp(v11353,v11354)==0); (void)v11355;
BV v11356=v11355;
if(!v11355.i){
const BV v11357=x_kind; (void)v11357;
const BV v11358=bt("DoWhileStmt"); (void)v11358;
const BV v11359=bb(b_cmp(v11357,v11358)==0); (void)v11359;
v11356=v11359;}
const BV v11360=v11356; (void)v11360;
if(v11360.i){
const BV v11361=x_c; (void)v11361;
const BV v11362=x_l; (void)v11362;
const BV v11363=x_b; (void)v11363;
const BV v11364=bb(0); (void)v11364;
const BV v11365=bb(0); (void)v11365;
const BV v11366=f_loanExpr(v11361, v11362, v11363, v11364, v11365); (void)v11366;
}
const BV v11367=x_kind; (void)v11367;
const BV v11368=bt("MatchStmt"); (void)v11368;
const BV v11369=bb(b_cmp(v11367,v11368)==0); (void)v11369;
BV v11370=v11369;
if(!v11369.i){
const BV v11371=x_kind; (void)v11371;
const BV v11372=bt("SelectStmt"); (void)v11372;
const BV v11373=bb(b_cmp(v11371,v11372)==0); (void)v11373;
v11370=v11373;}
const BV v11374=v11370; (void)v11374;
if(v11374.i){
const BV v11375=x_b; (void)v11375;
BV x_arms=v11375; (void)x_arms;
const BV v11376=b_num("2"); (void)v11376;
BV x_index=v11376; (void)x_index;
const BV v11377=x_kind; (void)v11377;
const BV v11378=bt("SelectStmt"); (void)v11378;
const BV v11379=bb(b_cmp(v11377,v11378)==0); (void)v11379;
if(v11379.i){
const BV v11380=x_a; (void)v11380;
x_arms=v11380;
const BV v11381=b_num("3"); (void)v11381;
x_index=v11381;
}
const BV v11382=x_c; (void)v11382;
const BV v11383=x_arms; (void)v11383;
const BV v11384=b_num("0"); (void)v11384;
const BV v11385=f_child(v11382, v11383, v11384); (void)v11385;
BV x_arm=v11385; (void)x_arm;
for(;;){
const BV v11386=x_arm; (void)v11386;
const BV v11387=b_num("0"); (void)v11387;
const BV v11388=bb(b_cmp(v11386,v11387)!=0); (void)v11388;
if(!v11388.i)break;
const BV v11389=x_c; (void)v11389;
const BV v11390=x_l; (void)v11390;
const BV v11391=x_c; (void)v11391;
const BV v11392=x_arm; (void)v11392;
const BV v11393=x_index; (void)v11393;
const BV v11394=f_child(v11391, v11392, v11393); (void)v11394;
const BV v11395=f_loanBlock(v11389, v11390, v11394); (void)v11395;
const BV v11396=x_c; (void)v11396;
const BV v11397=x_arm; (void)v11397;
const BV v11398=f_sibling(v11396, v11397); (void)v11398;
x_arm=v11398;
}
}
const BV v11400=b_num("1"); (void)v11400;
const BV v11401=b_num("4"); (void)v11401;
for(int v11399=v11400.i;v11399<v11401.i;v11399++){
BV x_i=bi(v11399); (void)x_i;
const BV v11402=x_c; (void)v11402;
const BV v11403=x_n; (void)v11403;
const BV v11404=x_i; (void)v11404;
const BV v11405=f_child(v11402, v11403, v11404); (void)v11405;
BV x_body=v11405; (void)x_body;
const BV v11406=x_c; (void)v11406;
const BV v11407=x_body; (void)v11407;
const BV v11408=f_tag(v11406, v11407); (void)v11408;
const BV v11409=bt("Block"); (void)v11409;
const BV v11410=bb(b_cmp(v11408,v11409)==0); (void)v11410;
if(v11410.i){
const BV v11411=x_c; (void)v11411;
const BV v11412=x_l; (void)v11412;
const BV v11413=x_body; (void)v11413;
const BV v11414=f_loanBlock(v11411, v11412, v11413); (void)v11414;
}
}
const BV v11415=x_l; (void)v11415;
return v11415;
return bi(0);}
BV f_loanBlock(BV x_c, BV x_initial, BV x_body){
(void)x_c;
(void)x_initial;
(void)x_body;
const BV v11416=bt("last"); (void)v11416;
const BV v11417=x_body; (void)v11417;
const BV v11418=b_int_to_text(v11417); (void)v11418;
const BV v11419=b_concat(v11416,v11418); (void)v11419;
const BV v11420=bt(":"); (void)v11420;
const BV v11421=b_concat(v11419,v11420); (void)v11421;
BV x_prefix=v11421; (void)x_prefix;
const BV v11423=x_body; (void)v11423;
const BV v11424=x_c; (void)v11424;
const BV v11425=b_field(v11424,1); (void)v11425;
const BV v11426=x_body; (void)v11426;
const BV v11427=b_at(v11425,v11426); (void)v11427;
for(int v11422=v11423.i;v11422<v11427.i;v11422++){
BV x_i=bi(v11422); (void)x_i;
const BV v11428=x_c; (void)v11428;
const BV v11429=b_field(v11428,0); (void)v11429;
const BV v11430=x_i; (void)v11430;
const BV v11431=b_at(v11429,v11430); (void)v11431;
const BV v11432=bt("NameExpr"); (void)v11432;
const BV v11433=bb(b_cmp(v11431,v11432)==0); (void)v11433;
BV v11434=v11433;
if(v11433.i){
const BV v11435=x_c; (void)v11435;
const BV v11436=b_field(v11435,0); (void)v11436;
const BV v11437=x_i; (void)v11437;
const BV v11438=b_num("1"); (void)v11438;
const BV v11439=bi((int32_t)((uint32_t)v11437.i-(uint32_t)v11438.i)); (void)v11439;
const BV v11440=b_at(v11436,v11439); (void)v11440;
const BV v11441=bt("("); (void)v11441;
const BV v11442=bb(b_cmp(v11440,v11441)==0); (void)v11442;
v11434=v11442;}
const BV v11443=v11434; (void)v11443;
if(v11443.i){
const BV v11444=x_c; (void)v11444;
const BV v11445=x_prefix; (void)v11445;
const BV v11446=x_c; (void)v11446;
const BV v11447=b_field(v11446,0); (void)v11447;
const BV v11448=x_i; (void)v11448;
const BV v11449=b_num("1"); (void)v11449;
const BV v11450=bi((int32_t)((uint32_t)v11448.i+(uint32_t)v11449.i)); (void)v11450;
const BV v11451=b_at(v11447,v11450); (void)v11451;
const BV v11452=b_concat(v11445,v11451); (void)v11452;
const BV v11453=x_i; (void)v11453;
const BV v11454=f_mark(v11444, v11452, v11453); (void)v11454;
}
}
const BV v11455=x_initial; (void)v11455;
BV x_l=v11455; (void)x_l;
const BV v11456=x_c; (void)v11456;
const BV v11457=x_c; (void)v11457;
const BV v11458=x_body; (void)v11458;
const BV v11459=b_num("1"); (void)v11459;
const BV v11460=f_child(v11457, v11458, v11459); (void)v11460;
const BV v11461=b_num("0"); (void)v11461;
const BV v11462=f_child(v11456, v11460, v11461); (void)v11462;
BV x_n=v11462; (void)x_n;
for(;;){
const BV v11463=x_n; (void)v11463;
const BV v11464=b_num("0"); (void)v11464;
const BV v11465=bb(b_cmp(v11463,v11464)!=0); (void)v11465;
BV v11466=v11465;
if(v11465.i){
const BV v11467=x_c; (void)v11467;
const BV v11468=b_field(v11467,3); (void)v11468;
const BV v11469=bt("!"); (void)v11469;
const BV v11470=b_at(v11468,v11469); (void)v11470;
const BV v11471=bt(""); (void)v11471;
const BV v11472=bb(b_cmp(v11470,v11471)==0); (void)v11472;
v11466=v11472;}
const BV v11473=v11466; (void)v11473;
if(!v11473.i)break;
const BV v11474=x_l; (void)v11474;
const BV v11475=b_field(v11474,0); (void)v11475;
const BV v11476=b_num("0"); (void)v11476;
const BV v11477=bb(b_cmp(v11475,v11476)!=0); (void)v11477;
if(v11477.i){
const BV v11478=x_c; (void)v11478;
const BV v11479=x_l; (void)v11479;
const BV v11480=bt(""); (void)v11480;
const BV v11481=x_prefix; (void)v11481;
const BV v11482=x_n; (void)v11482;
const BV v11483=f_loanFilter(v11478, v11479, v11480, v11481, v11482); (void)v11483;
x_l=v11483;
}
const BV v11484=x_c; (void)v11484;
const BV v11485=x_l; (void)v11485;
const BV v11486=x_n; (void)v11486;
const BV v11487=f_loanStatement(v11484, v11485, v11486); (void)v11487;
x_l=v11487;
const BV v11488=x_c; (void)v11488;
const BV v11489=x_n; (void)v11489;
const BV v11490=f_sibling(v11488, v11489); (void)v11490;
x_n=v11490;
}
return bi(0);}
BV f_loanFunction(BV x_c, BV x_n){
(void)x_c;
(void)x_n;
const BV v11491=x_c; (void)v11491;
const BV v11492=x_n; (void)v11492;
const BV v11493=b_num("4"); (void)v11493;
const BV v11494=f_child(v11491, v11492, v11493); (void)v11494;
BV x_body=v11494; (void)x_body;
const BV v11495=x_c; (void)v11495;
const BV v11496=x_n; (void)v11496;
const BV v11497=b_num("2"); (void)v11497;
const BV v11498=f_child(v11495, v11496, v11497); (void)v11498;
BV x_params=v11498; (void)x_params;
const BV v11499=bb(0); (void)v11499;
BV x_returnsRef=v11499; (void)x_returnsRef;
const BV v11500=x_c; (void)v11500;
const BV v11501=x_n; (void)v11501;
const BV v11502=f_tag(v11500, v11501); (void)v11502;
const BV v11503=bt("StageDecl"); (void)v11503;
const BV v11504=bb(b_cmp(v11502,v11503)==0); (void)v11504;
if(v11504.i){
const BV v11505=x_c; (void)v11505;
const BV v11506=x_n; (void)v11506;
const BV v11507=b_num("5"); (void)v11507;
const BV v11508=f_child(v11505, v11506, v11507); (void)v11508;
x_body=v11508;
const BV v11509=b_num("0"); (void)v11509;
x_params=v11509;
}else{
const BV v11510=x_c; (void)v11510;
const BV v11511=x_n; (void)v11511;
const BV v11512=b_num("3"); (void)v11512;
const BV v11513=f_typeAt(v11510, v11511, v11512); (void)v11513;
const BV v11514=f_isRef(v11513); (void)v11514;
x_returnsRef=v11514;
}
const BV v11516=x_body; (void)v11516;
const BV v11517=x_c; (void)v11517;
const BV v11518=b_field(v11517,1); (void)v11518;
const BV v11519=x_body; (void)v11519;
const BV v11520=b_at(v11518,v11519); (void)v11520;
for(int v11515=v11516.i;v11515<v11520.i;v11515++){
BV x_i=bi(v11515); (void)x_i;
const BV v11521=x_c; (void)v11521;
const BV v11522=b_field(v11521,0); (void)v11522;
const BV v11523=x_i; (void)v11523;
const BV v11524=b_at(v11522,v11523); (void)v11524;
const BV v11525=bt("BorrowExpr"); (void)v11525;
const BV v11526=bb(b_cmp(v11524,v11525)==0); (void)v11526;
BV v11527=v11526;
if(v11526.i){
const BV v11528=x_c; (void)v11528;
const BV v11529=b_field(v11528,0); (void)v11529;
const BV v11530=x_i; (void)v11530;
const BV v11531=b_num("1"); (void)v11531;
const BV v11532=bi((int32_t)((uint32_t)v11530.i-(uint32_t)v11531.i)); (void)v11532;
const BV v11533=b_at(v11529,v11532); (void)v11533;
const BV v11534=bt("("); (void)v11534;
const BV v11535=bb(b_cmp(v11533,v11534)==0); (void)v11535;
v11527=v11535;}
const BV v11536=v11527; (void)v11536;
if(v11536.i){
const BV v11537=x_c; (void)v11537;
const BV v11538=x_params; (void)v11538;
const BV v11539=b_num("0"); (void)v11539;
const BV v11540=f_child(v11537, v11538, v11539); (void)v11540;
BV x_p=v11540; (void)x_p;
for(;;){
const BV v11541=x_p; (void)v11541;
const BV v11542=b_num("0"); (void)v11542;
const BV v11543=bb(b_cmp(v11541,v11542)!=0); (void)v11543;
if(!v11543.i)break;
const BV v11544=x_c; (void)v11544;
const BV v11545=bt("param"); (void)v11545;
const BV v11546=x_params; (void)v11546;
const BV v11547=b_int_to_text(v11546); (void)v11547;
const BV v11548=b_concat(v11545,v11547); (void)v11548;
const BV v11549=bt(":"); (void)v11549;
const BV v11550=b_concat(v11548,v11549); (void)v11550;
const BV v11551=x_c; (void)v11551;
const BV v11552=x_p; (void)v11552;
const BV v11553=b_num("1"); (void)v11553;
const BV v11554=f_atom(v11551, v11552, v11553); (void)v11554;
const BV v11555=b_concat(v11550,v11554); (void)v11555;
const BV v11556=b_num("1"); (void)v11556;
const BV v11557=f_mark(v11544, v11555, v11556); (void)v11557;
const BV v11558=x_c; (void)v11558;
const BV v11559=x_p; (void)v11559;
const BV v11560=f_sibling(v11558, v11559); (void)v11560;
x_p=v11560;
}
const BV v11561=x_c; (void)v11561;
const BV v11562=x_params; (void)v11562;
const BV v11563=x_returnsRef; (void)v11563;
const BV v11564=f_emptyLoans(v11562, v11563); (void)v11564;
const BV v11565=x_body; (void)v11565;
const BV v11566=f_loanBlock(v11561, v11564, v11565); (void)v11566;
return bi(0);
}
}
return bi(0);}
BV f_checkLoans(BV x_c){
(void)x_c;
BV v11568=b_group(B_ARRAY,3);
const BV v11569=b_num("1"); (void)v11569;
v11568.items[0]=v11569;
const BV v11570=b_num("8"); (void)v11570;
v11568.items[1]=v11570;
const BV v11571=b_num("9"); (void)v11571;
v11568.items[2]=v11571;
const BV v11572=v11568; (void)v11572;
for(int v11567=0;v11567<v11572.len;v11567++){
BV x_index=v11572.items[v11567]; (void)x_index;
const BV v11573=x_c; (void)v11573;
const BV v11574=x_c; (void)v11574;
const BV v11575=b_num("1"); (void)v11575;
const BV v11576=x_index; (void)v11576;
const BV v11577=f_child(v11574, v11575, v11576); (void)v11577;
const BV v11578=b_num("0"); (void)v11578;
const BV v11579=f_child(v11573, v11577, v11578); (void)v11579;
BV x_n=v11579; (void)x_n;
for(;;){
const BV v11580=x_n; (void)v11580;
const BV v11581=b_num("0"); (void)v11581;
const BV v11582=bb(b_cmp(v11580,v11581)!=0); (void)v11582;
BV v11583=v11582;
if(v11582.i){
const BV v11584=x_c; (void)v11584;
const BV v11585=b_field(v11584,3); (void)v11585;
const BV v11586=bt("!"); (void)v11586;
const BV v11587=b_at(v11585,v11586); (void)v11587;
const BV v11588=bt(""); (void)v11588;
const BV v11589=bb(b_cmp(v11587,v11588)==0); (void)v11589;
v11583=v11589;}
const BV v11590=v11583; (void)v11590;
if(!v11590.i)break;
const BV v11591=x_index; (void)v11591;
const BV v11592=b_num("8"); (void)v11592;
const BV v11593=bb(b_cmp(v11591,v11592)==0); (void)v11593;
if(v11593.i){
const BV v11594=x_c; (void)v11594;
const BV v11595=x_c; (void)v11595;
const BV v11596=x_n; (void)v11596;
const BV v11597=b_num("3"); (void)v11597;
const BV v11598=f_child(v11595, v11596, v11597); (void)v11598;
const BV v11599=b_num("0"); (void)v11599;
const BV v11600=f_child(v11594, v11598, v11599); (void)v11600;
BV x_m=v11600; (void)x_m;
for(;;){
const BV v11601=x_m; (void)v11601;
const BV v11602=b_num("0"); (void)v11602;
const BV v11603=bb(b_cmp(v11601,v11602)!=0); (void)v11603;
if(!v11603.i)break;
const BV v11604=x_c; (void)v11604;
const BV v11605=x_m; (void)v11605;
const BV v11606=f_loanFunction(v11604, v11605); (void)v11606;
const BV v11607=x_c; (void)v11607;
const BV v11608=x_m; (void)v11608;
const BV v11609=f_sibling(v11607, v11608); (void)v11609;
x_m=v11609;
}
}else{
const BV v11610=x_c; (void)v11610;
const BV v11611=x_n; (void)v11611;
const BV v11612=f_loanFunction(v11610, v11611); (void)v11612;
}
const BV v11613=x_c; (void)v11613;
const BV v11614=x_n; (void)v11614;
const BV v11615=f_sibling(v11613, v11614); (void)v11615;
x_n=v11615;
}
}
const BV v11616=x_c; (void)v11616;
const BV v11617=b_field(v11616,3); (void)v11617;
const BV v11618=bt("!"); (void)v11618;
const BV v11619=b_at(v11617,v11618); (void)v11619;
return v11619;
return bi(0);}
BV f_lineOut(BV x_e, BV x_code){
(void)x_e;
(void)x_code;
const BV v11620=x_e; (void)v11620;
const BV v11621=b_field(v11620,2); (void)v11621;
BV x_counts=v11621; (void)x_counts;
const BV v11622=x_e; (void)v11622;
const BV v11623=b_field(v11622,1); (void)v11623;
BV x_lines=v11623; (void)x_lines;
const BV v11624=x_counts; (void)v11624;
const BV v11625=bt("line"); (void)v11625;
const BV v11626=b_at(v11624,v11625); (void)v11626;
BV x_i=v11626; (void)x_i;
const BV v11627=x_lines; (void)v11627;
const BV v11628=x_i; (void)v11628;
const BV v11629=x_code; (void)v11629;
b_put(v11627,v11628,v11629);
const BV v11630=x_counts; (void)v11630;
const BV v11631=bt("line"); (void)v11631;
const BV v11632=x_i; (void)v11632;
const BV v11633=b_num("1"); (void)v11633;
const BV v11634=bi((int32_t)((uint32_t)v11632.i+(uint32_t)v11633.i)); (void)v11634;
b_put(v11630,v11631,v11634);
return bi(0);}
BV f_fresh(BV x_e){
(void)x_e;
const BV v11635=x_e; (void)v11635;
const BV v11636=b_field(v11635,2); (void)v11636;
BV x_counts=v11636; (void)x_counts;
const BV v11637=x_counts; (void)v11637;
const BV v11638=bt("id"); (void)v11638;
const BV v11639=b_at(v11637,v11638); (void)v11639;
BV x_i=v11639; (void)x_i;
const BV v11640=x_counts; (void)v11640;
const BV v11641=bt("id"); (void)v11641;
const BV v11642=x_i; (void)v11642;
const BV v11643=b_num("1"); (void)v11643;
const BV v11644=bi((int32_t)((uint32_t)v11642.i+(uint32_t)v11643.i)); (void)v11644;
b_put(v11640,v11641,v11644);
const BV v11645=bt("v"); (void)v11645;
const BV v11646=x_i; (void)v11646;
const BV v11647=b_int_to_text(v11646); (void)v11647;
const BV v11648=b_concat(v11645,v11647); (void)v11648;
return v11648;
return bi(0);}
BV f_tempValue(BV x_e, BV x_rhs){
(void)x_e;
(void)x_rhs;
const BV v11649=x_e; (void)v11649;
const BV v11650=f_fresh(v11649); (void)v11650;
BV x_id=v11650; (void)x_id;
const BV v11651=x_e; (void)v11651;
const BV v11652=bt("const BV "); (void)v11652;
const BV v11653=x_id; (void)v11653;
const BV v11654=b_concat(v11652,v11653); (void)v11654;
const BV v11655=bt("="); (void)v11655;
const BV v11656=b_concat(v11654,v11655); (void)v11656;
const BV v11657=x_rhs; (void)v11657;
const BV v11658=b_concat(v11656,v11657); (void)v11658;
const BV v11659=bt("; (void)"); (void)v11659;
const BV v11660=b_concat(v11658,v11659); (void)v11660;
const BV v11661=x_id; (void)v11661;
const BV v11662=b_concat(v11660,v11661); (void)v11662;
const BV v11663=bt(";"); (void)v11663;
const BV v11664=b_concat(v11662,v11663); (void)v11664;
const BV v11665=f_lineOut(v11651, v11664); (void)v11665;
const BV v11666=x_id; (void)v11666;
return v11666;
return bi(0);}
BV f_prepareCells(BV x_e, BV x_n){
(void)x_e;
(void)x_n;
const BV v11667=x_e; (void)v11667;
const BV v11668=b_field(v11667,0); (void)v11668;
BV x_c=v11668; (void)x_c;
const BV v11669=x_e; (void)v11669;
const BV v11670=b_field(v11669,2); (void)v11670;
BV x_counters=v11670; (void)x_counters;
const BV v11671=x_counters; (void)v11671;
const BV v11672=bt("function"); (void)v11672;
const BV v11673=x_n; (void)v11673;
b_put(v11671,v11672,v11673);
const BV v11674=x_c; (void)v11674;
const BV v11675=x_n; (void)v11675;
const BV v11676=b_num("4"); (void)v11676;
const BV v11677=f_child(v11674, v11675, v11676); (void)v11677;
BV x_body=v11677; (void)x_body;
const BV v11679=x_body; (void)v11679;
const BV v11680=x_c; (void)v11680;
const BV v11681=b_field(v11680,1); (void)v11681;
const BV v11682=x_body; (void)v11682;
const BV v11683=b_at(v11681,v11682); (void)v11683;
for(int v11678=v11679.i;v11678<v11683.i;v11678++){
BV x_i=bi(v11678); (void)x_i;
const BV v11684=x_c; (void)v11684;
const BV v11685=b_field(v11684,0); (void)v11685;
const BV v11686=x_i; (void)v11686;
const BV v11687=b_at(v11685,v11686); (void)v11687;
const BV v11688=bt("BorrowExpr"); (void)v11688;
const BV v11689=bb(b_cmp(v11687,v11688)==0); (void)v11689;
BV v11690=v11689;
if(v11689.i){
const BV v11691=x_c; (void)v11691;
const BV v11692=b_field(v11691,0); (void)v11692;
const BV v11693=x_i; (void)v11693;
const BV v11694=b_num("1"); (void)v11694;
const BV v11695=bi((int32_t)((uint32_t)v11693.i-(uint32_t)v11694.i)); (void)v11695;
const BV v11696=b_at(v11692,v11695); (void)v11696;
const BV v11697=bt("("); (void)v11697;
const BV v11698=bb(b_cmp(v11696,v11697)==0); (void)v11698;
v11690=v11698;}
const BV v11699=v11690; (void)v11699;
if(v11699.i){
const BV v11700=x_c; (void)v11700;
const BV v11701=x_c; (void)v11701;
const BV v11702=x_i; (void)v11702;
const BV v11703=b_num("1"); (void)v11703;
const BV v11704=bi((int32_t)((uint32_t)v11702.i-(uint32_t)v11703.i)); (void)v11704;
const BV v11705=b_num("1"); (void)v11705;
const BV v11706=f_child(v11701, v11704, v11705); (void)v11706;
const BV v11707=f_rootNode(v11700, v11706); (void)v11707;
BV x_root=v11707; (void)x_root;
const BV v11708=x_c; (void)v11708;
const BV v11709=x_root; (void)v11709;
const BV v11710=f_tag(v11708, v11709); (void)v11710;
const BV v11711=bt("NameExpr"); (void)v11711;
const BV v11712=bb(b_cmp(v11710,v11711)==0); (void)v11712;
if(v11712.i){
const BV v11713=x_c; (void)v11713;
const BV v11714=bt("cell:"); (void)v11714;
const BV v11715=x_c; (void)v11715;
const BV v11716=x_root; (void)v11716;
const BV v11717=b_num("1"); (void)v11717;
const BV v11718=f_atom(v11715, v11716, v11717); (void)v11718;
const BV v11719=b_concat(v11714,v11718); (void)v11719;
const BV v11720=x_n; (void)v11720;
const BV v11721=f_mark(v11713, v11719, v11720); (void)v11721;
}
}
}
return bi(0);}
BV f_needsCell(BV x_e, BV x_name){
(void)x_e;
(void)x_name;
const BV v11722=x_e; (void)v11722;
const BV v11723=b_field(v11722,0); (void)v11723;
const BV v11724=bt("cell:"); (void)v11724;
const BV v11725=x_name; (void)v11725;
const BV v11726=b_concat(v11724,v11725); (void)v11726;
const BV v11727=f_number(v11723, v11726); (void)v11727;
const BV v11728=x_e; (void)v11728;
const BV v11729=b_field(v11728,2); (void)v11729;
const BV v11730=bt("function"); (void)v11730;
const BV v11731=b_at(v11729,v11730); (void)v11731;
const BV v11732=bb(b_cmp(v11727,v11731)==0); (void)v11732;
return v11732;
return bi(0);}
BV f_bindingRead(BV x_e, BV x_name){
(void)x_e;
(void)x_name;
const BV v11733=x_e; (void)v11733;
const BV v11734=x_name; (void)v11734;
const BV v11735=f_needsCell(v11733, v11734); (void)v11735;
if(v11735.i){
const BV v11736=bt("b_load(x_"); (void)v11736;
const BV v11737=x_name; (void)v11737;
const BV v11738=b_concat(v11736,v11737); (void)v11738;
const BV v11739=bt(")"); (void)v11739;
const BV v11740=b_concat(v11738,v11739); (void)v11740;
return v11740;
}
const BV v11741=bt("x_"); (void)v11741;
const BV v11742=x_name; (void)v11742;
const BV v11743=b_concat(v11741,v11742); (void)v11743;
return v11743;
return bi(0);}
BV f_bindingWrite(BV x_e, BV x_name, BV x_value){
(void)x_e;
(void)x_name;
(void)x_value;
const BV v11744=x_e; (void)v11744;
const BV v11745=x_name; (void)v11745;
const BV v11746=f_needsCell(v11744, v11745); (void)v11746;
if(v11746.i){
const BV v11747=x_e; (void)v11747;
const BV v11748=bt("b_store(x_"); (void)v11748;
const BV v11749=x_name; (void)v11749;
const BV v11750=b_concat(v11748,v11749); (void)v11750;
const BV v11751=bt(","); (void)v11751;
const BV v11752=b_concat(v11750,v11751); (void)v11752;
const BV v11753=x_value; (void)v11753;
const BV v11754=b_concat(v11752,v11753); (void)v11754;
const BV v11755=bt(");"); (void)v11755;
const BV v11756=b_concat(v11754,v11755); (void)v11756;
const BV v11757=f_lineOut(v11747, v11756); (void)v11757;
}else{
const BV v11758=x_e; (void)v11758;
const BV v11759=bt("x_"); (void)v11759;
const BV v11760=x_name; (void)v11760;
const BV v11761=b_concat(v11759,v11760); (void)v11761;
const BV v11762=bt("="); (void)v11762;
const BV v11763=b_concat(v11761,v11762); (void)v11763;
const BV v11764=x_value; (void)v11764;
const BV v11765=b_concat(v11763,v11764); (void)v11765;
const BV v11766=bt(";"); (void)v11766;
const BV v11767=b_concat(v11765,v11766); (void)v11767;
const BV v11768=f_lineOut(v11758, v11767); (void)v11768;
}
return bi(0);}
BV f_emitObject(BV x_e, BV x_n){
(void)x_e;
(void)x_n;
const BV v11769=x_e; (void)v11769;
const BV v11770=x_n; (void)v11770;
const BV v11771=f_emitValue(v11769, v11770); (void)v11771;
BV x_value=v11771; (void)x_value;
const BV v11772=x_e; (void)v11772;
const BV v11773=x_n; (void)v11773;
const BV v11774=f_concrete(v11772, v11773); (void)v11774;
const BV v11775=f_isRef(v11774); (void)v11775;
if(v11775.i){
const BV v11776=x_e; (void)v11776;
const BV v11777=bt("b_load("); (void)v11777;
const BV v11778=x_value; (void)v11778;
const BV v11779=b_concat(v11777,v11778); (void)v11779;
const BV v11780=bt(")"); (void)v11780;
const BV v11781=b_concat(v11779,v11780); (void)v11781;
const BV v11782=f_tempValue(v11776, v11781); (void)v11782;
return v11782;
}
const BV v11783=x_value; (void)v11783;
return v11783;
return bi(0);}
BV f_emitAddress(BV x_e, BV x_n, BV x_mode){
(void)x_e;
(void)x_n;
(void)x_mode;
const BV v11784=x_e; (void)v11784;
const BV v11785=b_field(v11784,0); (void)v11785;
BV x_c=v11785; (void)x_c;
const BV v11786=x_c; (void)v11786;
const BV v11787=x_n; (void)v11787;
const BV v11788=f_tag(v11786, v11787); (void)v11788;
BV x_kind=v11788; (void)x_kind;
const BV v11789=x_c; (void)v11789;
const BV v11790=x_n; (void)v11790;
const BV v11791=b_num("1"); (void)v11791;
const BV v11792=f_child(v11789, v11790, v11791); (void)v11792;
BV x_obj=v11792; (void)x_obj;
const BV v11793=x_kind; (void)v11793;
const BV v11794=bt("NameExpr"); (void)v11794;
const BV v11795=bb(b_cmp(v11793,v11794)==0); (void)v11795;
if(v11795.i){
const BV v11796=x_c; (void)v11796;
const BV v11797=b_field(v11796,0); (void)v11797;
const BV v11798=x_obj; (void)v11798;
const BV v11799=b_at(v11797,v11798); (void)v11799;
BV x_name=v11799; (void)x_name;
const BV v11800=x_e; (void)v11800;
const BV v11801=x_name; (void)v11801;
const BV v11802=f_needsCell(v11800, v11801); (void)v11802;
const BV v11803=bb(!v11802.i); (void)v11803;
if(v11803.i){
const BV v11804=x_e; (void)v11804;
const BV v11805=bt("unaddressable binding "); (void)v11805;
const BV v11806=x_name; (void)v11806;
const BV v11807=b_concat(v11805,v11806); (void)v11807;
const BV v11808=f_unsupported(v11804, v11807); (void)v11808;
return v11808;
}
const BV v11809=x_e; (void)v11809;
const BV v11810=bt("b_access(x_"); (void)v11810;
const BV v11811=x_name; (void)v11811;
const BV v11812=b_concat(v11810,v11811); (void)v11812;
const BV v11813=bt(","); (void)v11813;
const BV v11814=b_concat(v11812,v11813); (void)v11814;
const BV v11815=x_mode; (void)v11815;
const BV v11816=b_concat(v11814,v11815); (void)v11816;
const BV v11817=bt(")"); (void)v11817;
const BV v11818=b_concat(v11816,v11817); (void)v11818;
const BV v11819=f_tempValue(v11809, v11818); (void)v11819;
return v11819;
}
const BV v11820=x_kind; (void)v11820;
const BV v11821=bt("DerefExpr"); (void)v11821;
const BV v11822=bb(b_cmp(v11820,v11821)==0); (void)v11822;
if(v11822.i){
const BV v11823=x_e; (void)v11823;
const BV v11824=x_obj; (void)v11824;
const BV v11825=f_emitValue(v11823, v11824); (void)v11825;
BV x_refValue=v11825; (void)x_refValue;
const BV v11826=x_e; (void)v11826;
const BV v11827=bt("b_access("); (void)v11827;
const BV v11828=x_refValue; (void)v11828;
const BV v11829=b_concat(v11827,v11828); (void)v11829;
const BV v11830=bt(","); (void)v11830;
const BV v11831=b_concat(v11829,v11830); (void)v11831;
const BV v11832=x_mode; (void)v11832;
const BV v11833=b_concat(v11831,v11832); (void)v11833;
const BV v11834=bt(")"); (void)v11834;
const BV v11835=b_concat(v11833,v11834); (void)v11835;
const BV v11836=f_tempValue(v11826, v11835); (void)v11836;
return v11836;
}
const BV v11837=x_kind; (void)v11837;
const BV v11838=bt("FieldExpr"); (void)v11838;
const BV v11839=bb(b_cmp(v11837,v11838)==0); (void)v11839;
if(v11839.i){
const BV v11840=bt(""); (void)v11840;
BV x_parent=v11840; (void)x_parent;
const BV v11841=x_e; (void)v11841;
const BV v11842=x_obj; (void)v11842;
const BV v11843=f_concrete(v11841, v11842); (void)v11843;
const BV v11844=f_isRef(v11843); (void)v11844;
if(v11844.i){
const BV v11845=x_e; (void)v11845;
const BV v11846=x_obj; (void)v11846;
const BV v11847=f_emitValue(v11845, v11846); (void)v11847;
x_parent=v11847;
}else{
const BV v11848=x_e; (void)v11848;
const BV v11849=x_obj; (void)v11849;
const BV v11850=x_mode; (void)v11850;
const BV v11851=f_emitAddress(v11848, v11849, v11850); (void)v11851;
x_parent=v11851;
}
const BV v11852=x_e; (void)v11852;
const BV v11853=x_obj; (void)v11853;
const BV v11854=x_c; (void)v11854;
const BV v11855=x_n; (void)v11855;
const BV v11856=b_num("2"); (void)v11856;
const BV v11857=f_atom(v11854, v11855, v11856); (void)v11857;
const BV v11858=f_projection(v11852, v11853, v11857); (void)v11858;
BV x_field=v11858; (void)x_field;
const BV v11859=x_e; (void)v11859;
const BV v11860=bt("b_member_ref("); (void)v11860;
const BV v11861=x_parent; (void)v11861;
const BV v11862=b_concat(v11860,v11861); (void)v11862;
const BV v11863=bt(","); (void)v11863;
const BV v11864=b_concat(v11862,v11863); (void)v11864;
const BV v11865=x_field; (void)v11865;
const BV v11866=b_concat(v11864,v11865); (void)v11866;
const BV v11867=bt(","); (void)v11867;
const BV v11868=b_concat(v11866,v11867); (void)v11868;
const BV v11869=x_mode; (void)v11869;
const BV v11870=b_concat(v11868,v11869); (void)v11870;
const BV v11871=bt(")"); (void)v11871;
const BV v11872=b_concat(v11870,v11871); (void)v11872;
const BV v11873=f_tempValue(v11859, v11872); (void)v11873;
return v11873;
}
const BV v11874=x_kind; (void)v11874;
const BV v11875=bt("IndexExpr"); (void)v11875;
const BV v11876=bb(b_cmp(v11874,v11875)==0); (void)v11876;
if(v11876.i){
const BV v11877=x_e; (void)v11877;
const BV v11878=x_obj; (void)v11878;
const BV v11879=f_emitObject(v11877, v11878); (void)v11879;
BV x_container=v11879; (void)x_container;
const BV v11880=x_e; (void)v11880;
const BV v11881=x_c; (void)v11881;
const BV v11882=x_n; (void)v11882;
const BV v11883=b_num("2"); (void)v11883;
const BV v11884=f_child(v11881, v11882, v11883); (void)v11884;
const BV v11885=f_emitValue(v11880, v11884); (void)v11885;
BV x_index=v11885; (void)x_index;
const BV v11886=x_e; (void)v11886;
const BV v11887=bt("b_index_ref("); (void)v11887;
const BV v11888=x_container; (void)v11888;
const BV v11889=b_concat(v11887,v11888); (void)v11889;
const BV v11890=bt(","); (void)v11890;
const BV v11891=b_concat(v11889,v11890); (void)v11891;
const BV v11892=x_index; (void)v11892;
const BV v11893=b_concat(v11891,v11892); (void)v11893;
const BV v11894=bt(","); (void)v11894;
const BV v11895=b_concat(v11893,v11894); (void)v11895;
const BV v11896=x_mode; (void)v11896;
const BV v11897=b_concat(v11895,v11896); (void)v11897;
const BV v11898=bt(")"); (void)v11898;
const BV v11899=b_concat(v11897,v11898); (void)v11899;
const BV v11900=f_tempValue(v11886, v11899); (void)v11900;
return v11900;
}
const BV v11901=x_mode; (void)v11901;
const BV v11902=bt("1"); (void)v11902;
const BV v11903=bb(b_cmp(v11901,v11902)==0); (void)v11903;
if(v11903.i){
const BV v11904=x_e; (void)v11904;
const BV v11905=bt("mutable temporary"); (void)v11905;
const BV v11906=f_unsupported(v11904, v11905); (void)v11906;
return v11906;
}
const BV v11907=x_e; (void)v11907;
const BV v11908=x_n; (void)v11908;
const BV v11909=f_emitValue(v11907, v11908); (void)v11909;
BV x_value=v11909; (void)x_value;
const BV v11910=x_e; (void)v11910;
const BV v11911=bt("b_access(b_cell("); (void)v11911;
const BV v11912=x_value; (void)v11912;
const BV v11913=b_concat(v11911,v11912); (void)v11913;
const BV v11914=bt("),0)"); (void)v11914;
const BV v11915=b_concat(v11913,v11914); (void)v11915;
const BV v11916=f_tempValue(v11910, v11915); (void)v11916;
return v11916;
return bi(0);}
BV f_slot(BV x_e, BV x_name, BV x_value){
(void)x_e;
(void)x_name;
(void)x_value;
const BV v11917=x_e; (void)v11917;
const BV v11918=x_name; (void)v11918;
const BV v11919=f_needsCell(v11917, v11918); (void)v11919;
if(v11919.i){
const BV v11920=x_e; (void)v11920;
const BV v11921=bt("BV x_"); (void)v11921;
const BV v11922=x_name; (void)v11922;
const BV v11923=b_concat(v11921,v11922); (void)v11923;
const BV v11924=bt("=b_cell("); (void)v11924;
const BV v11925=b_concat(v11923,v11924); (void)v11925;
const BV v11926=x_value; (void)v11926;
const BV v11927=b_concat(v11925,v11926); (void)v11927;
const BV v11928=bt("); (void)x_"); (void)v11928;
const BV v11929=b_concat(v11927,v11928); (void)v11929;
const BV v11930=x_name; (void)v11930;
const BV v11931=b_concat(v11929,v11930); (void)v11931;
const BV v11932=bt(";"); (void)v11932;
const BV v11933=b_concat(v11931,v11932); (void)v11933;
const BV v11934=f_lineOut(v11920, v11933); (void)v11934;
return bi(0);
}
const BV v11935=x_e; (void)v11935;
const BV v11936=bt("BV x_"); (void)v11936;
const BV v11937=x_name; (void)v11937;
const BV v11938=b_concat(v11936,v11937); (void)v11938;
const BV v11939=bt("="); (void)v11939;
const BV v11940=b_concat(v11938,v11939); (void)v11940;
const BV v11941=x_value; (void)v11941;
const BV v11942=b_concat(v11940,v11941); (void)v11942;
const BV v11943=bt("; (void)x_"); (void)v11943;
const BV v11944=b_concat(v11942,v11943); (void)v11944;
const BV v11945=x_name; (void)v11945;
const BV v11946=b_concat(v11944,v11945); (void)v11946;
const BV v11947=bt(";"); (void)v11947;
const BV v11948=b_concat(v11946,v11947); (void)v11948;
const BV v11949=f_lineOut(v11935, v11948); (void)v11949;
return bi(0);}
BV f_unsupported(BV x_e, BV x_what){
(void)x_e;
(void)x_what;
const BV v11950=x_e; (void)v11950;
const BV v11951=b_field(v11950,0); (void)v11951;
const BV v11952=bt("bootstrap backend does not support "); (void)v11952;
const BV v11953=x_what; (void)v11953;
const BV v11954=b_concat(v11952,v11953); (void)v11954;
const BV v11955=f_reject(v11951, v11954); (void)v11955;
const BV v11956=bt("bi(0)"); (void)v11956;
return v11956;
return bi(0);}
BV f_fieldIndex(BV x_c, BV x_list, BV x_field){
(void)x_c;
(void)x_list;
(void)x_field;
const BV v11957=x_c; (void)v11957;
const BV v11958=x_list; (void)v11958;
const BV v11959=b_num("0"); (void)v11959;
const BV v11960=f_child(v11957, v11958, v11959); (void)v11960;
BV x_item=v11960; (void)x_item;
const BV v11961=b_num("0"); (void)v11961;
BV x_index=v11961; (void)x_index;
for(;;){
const BV v11962=x_item; (void)v11962;
const BV v11963=b_num("0"); (void)v11963;
const BV v11964=bb(b_cmp(v11962,v11963)!=0); (void)v11964;
if(!v11964.i)break;
const BV v11965=x_c; (void)v11965;
const BV v11966=x_item; (void)v11966;
const BV v11967=b_num("1"); (void)v11967;
const BV v11968=f_atom(v11965, v11966, v11967); (void)v11968;
const BV v11969=x_field; (void)v11969;
const BV v11970=bb(b_cmp(v11968,v11969)==0); (void)v11970;
if(v11970.i){
const BV v11971=x_index; (void)v11971;
return v11971;
}
const BV v11972=x_index; (void)v11972;
const BV v11973=b_num("1"); (void)v11973;
const BV v11974=bi((int32_t)((uint32_t)v11972.i+(uint32_t)v11973.i)); (void)v11974;
x_index=v11974;
const BV v11975=x_c; (void)v11975;
const BV v11976=x_item; (void)v11976;
const BV v11977=f_sibling(v11975, v11976); (void)v11977;
x_item=v11977;
}
const BV v11978=x_c; (void)v11978;
const BV v11979=bt("unknown projection "); (void)v11979;
const BV v11980=x_field; (void)v11980;
const BV v11981=b_concat(v11979,v11980); (void)v11981;
const BV v11982=f_reject(v11978, v11981); (void)v11982;
const BV v11983=b_num("0"); (void)v11983;
return v11983;
return bi(0);}
BV f_projection(BV x_e, BV x_obj, BV x_field){
(void)x_e;
(void)x_obj;
(void)x_field;
const BV v11984=x_e; (void)v11984;
const BV v11985=b_field(v11984,0); (void)v11985;
BV x_c=v11985; (void)x_c;
const BV v11986=x_c; (void)v11986;
const BV v11987=bt("record:"); (void)v11987;
const BV v11988=x_e; (void)v11988;
const BV v11989=x_obj; (void)v11989;
const BV v11990=f_concrete(v11988, v11989); (void)v11990;
const BV v11991=f_targetType(v11990); (void)v11991;
const BV v11992=f_baseType(v11991); (void)v11992;
const BV v11993=b_concat(v11987,v11992); (void)v11993;
const BV v11994=f_number(v11986, v11993); (void)v11994;
BV x_decl=v11994; (void)x_decl;
const BV v11995=x_c; (void)v11995;
const BV v11996=x_c; (void)v11996;
const BV v11997=x_decl; (void)v11997;
const BV v11998=b_num("2"); (void)v11998;
const BV v11999=f_child(v11996, v11997, v11998); (void)v11999;
const BV v12000=x_field; (void)v12000;
const BV v12001=f_fieldIndex(v11995, v11999, v12000); (void)v12001;
const BV v12002=b_int_to_text(v12001); (void)v12002;
return v12002;
return bi(0);}
BV f_emitBinary(BV x_e, BV x_n){
(void)x_e;
(void)x_n;
const BV v12003=x_e; (void)v12003;
const BV v12004=b_field(v12003,0); (void)v12004;
BV x_c=v12004; (void)x_c;
const BV v12005=x_c; (void)v12005;
const BV v12006=x_n; (void)v12006;
const BV v12007=b_num("1"); (void)v12007;
const BV v12008=f_child(v12005, v12006, v12007); (void)v12008;
BV x_a=v12008; (void)x_a;
const BV v12009=x_c; (void)v12009;
const BV v12010=x_n; (void)v12010;
const BV v12011=b_num("2"); (void)v12011;
const BV v12012=f_atom(v12009, v12010, v12011); (void)v12012;
BV x_op=v12012; (void)x_op;
const BV v12013=x_e; (void)v12013;
const BV v12014=x_a; (void)v12014;
const BV v12015=f_emitValue(v12013, v12014); (void)v12015;
BV x_left=v12015; (void)x_left;
const BV v12016=x_op; (void)v12016;
const BV v12017=bt("&&"); (void)v12017;
const BV v12018=bb(b_cmp(v12016,v12017)==0); (void)v12018;
BV v12019=v12018;
if(!v12018.i){
const BV v12020=x_op; (void)v12020;
const BV v12021=bt("||"); (void)v12021;
const BV v12022=bb(b_cmp(v12020,v12021)==0); (void)v12022;
v12019=v12022;}
const BV v12023=v12019; (void)v12023;
if(v12023.i){
const BV v12024=x_e; (void)v12024;
const BV v12025=f_fresh(v12024); (void)v12025;
BV x_join=v12025; (void)x_join;
const BV v12026=x_e; (void)v12026;
const BV v12027=bt("BV "); (void)v12027;
const BV v12028=x_join; (void)v12028;
const BV v12029=b_concat(v12027,v12028); (void)v12029;
const BV v12030=bt("="); (void)v12030;
const BV v12031=b_concat(v12029,v12030); (void)v12031;
const BV v12032=x_left; (void)v12032;
const BV v12033=b_concat(v12031,v12032); (void)v12033;
const BV v12034=bt(";"); (void)v12034;
const BV v12035=b_concat(v12033,v12034); (void)v12035;
const BV v12036=f_lineOut(v12026, v12035); (void)v12036;
const BV v12037=x_left; (void)v12037;
const BV v12038=bt(".i"); (void)v12038;
const BV v12039=b_concat(v12037,v12038); (void)v12039;
BV x_test=v12039; (void)x_test;
const BV v12040=x_op; (void)v12040;
const BV v12041=bt("||"); (void)v12041;
const BV v12042=bb(b_cmp(v12040,v12041)==0); (void)v12042;
if(v12042.i){
const BV v12043=bt("!"); (void)v12043;
const BV v12044=x_test; (void)v12044;
const BV v12045=b_concat(v12043,v12044); (void)v12045;
x_test=v12045;
}
const BV v12046=x_e; (void)v12046;
const BV v12047=bt("if("); (void)v12047;
const BV v12048=x_test; (void)v12048;
const BV v12049=b_concat(v12047,v12048); (void)v12049;
const BV v12050=bt("){"); (void)v12050;
const BV v12051=b_concat(v12049,v12050); (void)v12051;
const BV v12052=f_lineOut(v12046, v12051); (void)v12052;
const BV v12053=x_e; (void)v12053;
const BV v12054=x_c; (void)v12054;
const BV v12055=x_n; (void)v12055;
const BV v12056=b_num("3"); (void)v12056;
const BV v12057=f_child(v12054, v12055, v12056); (void)v12057;
const BV v12058=f_emitValue(v12053, v12057); (void)v12058;
BV x_rhs=v12058; (void)x_rhs;
const BV v12059=x_e; (void)v12059;
const BV v12060=x_join; (void)v12060;
const BV v12061=bt("="); (void)v12061;
const BV v12062=b_concat(v12060,v12061); (void)v12062;
const BV v12063=x_rhs; (void)v12063;
const BV v12064=b_concat(v12062,v12063); (void)v12064;
const BV v12065=bt(";}"); (void)v12065;
const BV v12066=b_concat(v12064,v12065); (void)v12066;
const BV v12067=f_lineOut(v12059, v12066); (void)v12067;
const BV v12068=x_e; (void)v12068;
const BV v12069=x_join; (void)v12069;
const BV v12070=f_tempValue(v12068, v12069); (void)v12070;
return v12070;
}
const BV v12071=x_e; (void)v12071;
const BV v12072=x_c; (void)v12072;
const BV v12073=x_n; (void)v12073;
const BV v12074=b_num("3"); (void)v12074;
const BV v12075=f_child(v12072, v12073, v12074); (void)v12075;
const BV v12076=f_emitValue(v12071, v12075); (void)v12076;
BV x_right=v12076; (void)x_right;
const BV v12077=x_op; (void)v12077;
const BV v12078=f_power(v12077); (void)v12078;
const BV v12079=b_num("4"); (void)v12079;
const BV v12080=bb(b_cmp(v12078,v12079)<=0); (void)v12080;
if(v12080.i){
const BV v12081=x_e; (void)v12081;
const BV v12082=x_a; (void)v12082;
const BV v12083=f_concrete(v12081, v12082); (void)v12083;
BV x_ty=v12083; (void)x_ty;
const BV v12084=x_ty; (void)v12084;
const BV v12085=bt("Text"); (void)v12085;
const BV v12086=bb(b_cmp(v12084,v12085)!=0); (void)v12086;
BV v12087=v12086;
if(v12086.i){
const BV v12088=x_ty; (void)v12088;
const BV v12089=bt("Bytes"); (void)v12089;
const BV v12090=bb(b_cmp(v12088,v12089)!=0); (void)v12090;
v12087=v12090;}
const BV v12091=v12087; (void)v12091;
BV v12092=v12091;
if(v12091.i){
const BV v12093=x_ty; (void)v12093;
const BV v12094=bt("Int32"); (void)v12094;
const BV v12095=bb(b_cmp(v12093,v12094)!=0); (void)v12095;
v12092=v12095;}
const BV v12096=v12092; (void)v12096;
BV v12097=v12096;
if(v12096.i){
const BV v12098=x_ty; (void)v12098;
const BV v12099=bt("Bool"); (void)v12099;
const BV v12100=bb(b_cmp(v12098,v12099)!=0); (void)v12100;
v12097=v12100;}
const BV v12101=v12097; (void)v12101;
if(v12101.i){
const BV v12102=x_e; (void)v12102;
const BV v12103=bt("comparison of "); (void)v12103;
const BV v12104=x_ty; (void)v12104;
const BV v12105=b_concat(v12103,v12104); (void)v12105;
const BV v12106=f_unsupported(v12102, v12105); (void)v12106;
return v12106;
}
const BV v12107=x_e; (void)v12107;
const BV v12108=bt("bb(b_cmp("); (void)v12108;
const BV v12109=x_left; (void)v12109;
const BV v12110=b_concat(v12108,v12109); (void)v12110;
const BV v12111=bt(","); (void)v12111;
const BV v12112=b_concat(v12110,v12111); (void)v12112;
const BV v12113=x_right; (void)v12113;
const BV v12114=b_concat(v12112,v12113); (void)v12114;
const BV v12115=bt(")"); (void)v12115;
const BV v12116=b_concat(v12114,v12115); (void)v12116;
const BV v12117=x_op; (void)v12117;
const BV v12118=b_concat(v12116,v12117); (void)v12118;
const BV v12119=bt("0)"); (void)v12119;
const BV v12120=b_concat(v12118,v12119); (void)v12120;
const BV v12121=f_tempValue(v12107, v12120); (void)v12121;
return v12121;
}
const BV v12122=x_op; (void)v12122;
const BV v12123=bt("+"); (void)v12123;
const BV v12124=bb(b_cmp(v12122,v12123)==0); (void)v12124;
BV v12125=v12124;
if(v12124.i){
const BV v12126=x_e; (void)v12126;
const BV v12127=x_n; (void)v12127;
const BV v12128=f_concrete(v12126, v12127); (void)v12128;
const BV v12129=bt("Text"); (void)v12129;
const BV v12130=bb(b_cmp(v12128,v12129)==0); (void)v12130;
v12125=v12130;}
const BV v12131=v12125; (void)v12131;
if(v12131.i){
const BV v12132=x_e; (void)v12132;
const BV v12133=bt("b_concat("); (void)v12133;
const BV v12134=x_left; (void)v12134;
const BV v12135=b_concat(v12133,v12134); (void)v12135;
const BV v12136=bt(","); (void)v12136;
const BV v12137=b_concat(v12135,v12136); (void)v12137;
const BV v12138=x_right; (void)v12138;
const BV v12139=b_concat(v12137,v12138); (void)v12139;
const BV v12140=bt(")"); (void)v12140;
const BV v12141=b_concat(v12139,v12140); (void)v12141;
const BV v12142=f_tempValue(v12132, v12141); (void)v12142;
return v12142;
}
const BV v12143=x_op; (void)v12143;
const BV v12144=bt("/"); (void)v12144;
const BV v12145=bb(b_cmp(v12143,v12144)==0); (void)v12145;
BV v12146=v12145;
if(!v12145.i){
const BV v12147=x_op; (void)v12147;
const BV v12148=bt("%"); (void)v12148;
const BV v12149=bb(b_cmp(v12147,v12148)==0); (void)v12149;
v12146=v12149;}
const BV v12150=v12146; (void)v12150;
if(v12150.i){
const BV v12151=bt("0"); (void)v12151;
BV x_rem=v12151; (void)x_rem;
const BV v12152=x_op; (void)v12152;
const BV v12153=bt("%"); (void)v12153;
const BV v12154=bb(b_cmp(v12152,v12153)==0); (void)v12154;
if(v12154.i){
const BV v12155=bt("1"); (void)v12155;
x_rem=v12155;
}
const BV v12156=x_e; (void)v12156;
const BV v12157=bt("b_div("); (void)v12157;
const BV v12158=x_left; (void)v12158;
const BV v12159=b_concat(v12157,v12158); (void)v12159;
const BV v12160=bt(","); (void)v12160;
const BV v12161=b_concat(v12159,v12160); (void)v12161;
const BV v12162=x_right; (void)v12162;
const BV v12163=b_concat(v12161,v12162); (void)v12163;
const BV v12164=bt(","); (void)v12164;
const BV v12165=b_concat(v12163,v12164); (void)v12165;
const BV v12166=x_rem; (void)v12166;
const BV v12167=b_concat(v12165,v12166); (void)v12167;
const BV v12168=bt(")"); (void)v12168;
const BV v12169=b_concat(v12167,v12168); (void)v12169;
const BV v12170=f_tempValue(v12156, v12169); (void)v12170;
return v12170;
}
const BV v12171=x_op; (void)v12171;
const BV v12172=bt("<<"); (void)v12172;
const BV v12173=bb(b_cmp(v12171,v12172)==0); (void)v12173;
BV v12174=v12173;
if(!v12173.i){
const BV v12175=x_op; (void)v12175;
const BV v12176=bt(">>"); (void)v12176;
const BV v12177=bb(b_cmp(v12175,v12176)==0); (void)v12177;
v12174=v12177;}
const BV v12178=v12174; (void)v12178;
if(v12178.i){
const BV v12179=x_e; (void)v12179;
const BV v12180=bt("shift"); (void)v12180;
const BV v12181=f_unsupported(v12179, v12180); (void)v12181;
return v12181;
}
const BV v12182=x_e; (void)v12182;
const BV v12183=bt("bi((int32_t)((uint32_t)"); (void)v12183;
const BV v12184=x_left; (void)v12184;
const BV v12185=b_concat(v12183,v12184); (void)v12185;
const BV v12186=bt(".i"); (void)v12186;
const BV v12187=b_concat(v12185,v12186); (void)v12187;
const BV v12188=x_op; (void)v12188;
const BV v12189=b_concat(v12187,v12188); (void)v12189;
const BV v12190=bt("(uint32_t)"); (void)v12190;
const BV v12191=b_concat(v12189,v12190); (void)v12191;
const BV v12192=x_right; (void)v12192;
const BV v12193=b_concat(v12191,v12192); (void)v12193;
const BV v12194=bt(".i))"); (void)v12194;
const BV v12195=b_concat(v12193,v12194); (void)v12195;
const BV v12196=f_tempValue(v12182, v12195); (void)v12196;
return v12196;
return bi(0);}
BV f_emitGroup(BV x_e, BV x_items, BV x_kind, BV x_fields, BV x_variant){
(void)x_e;
(void)x_items;
(void)x_kind;
(void)x_fields;
(void)x_variant;
const BV v12197=x_e; (void)v12197;
const BV v12198=b_field(v12197,0); (void)v12198;
BV x_c=v12198; (void)x_c;
const BV v12199=x_e; (void)v12199;
const BV v12200=f_fresh(v12199); (void)v12200;
BV x_builder=v12200; (void)x_builder;
const BV v12201=b_num("0"); (void)v12201;
BV x_i=v12201; (void)x_i;
const BV v12202=x_variant; (void)v12202;
const BV v12203=b_num("0"); (void)v12203;
const BV v12204=bb(b_cmp(v12202,v12203)>=0); (void)v12204;
if(v12204.i){
const BV v12205=b_num("1"); (void)v12205;
x_i=v12205;
}
const BV v12206=x_e; (void)v12206;
const BV v12207=bt("BV "); (void)v12207;
const BV v12208=x_builder; (void)v12208;
const BV v12209=b_concat(v12207,v12208); (void)v12209;
const BV v12210=bt("=b_group("); (void)v12210;
const BV v12211=b_concat(v12209,v12210); (void)v12211;
const BV v12212=x_kind; (void)v12212;
const BV v12213=b_concat(v12211,v12212); (void)v12213;
const BV v12214=bt(","); (void)v12214;
const BV v12215=b_concat(v12213,v12214); (void)v12215;
const BV v12216=x_c; (void)v12216;
const BV v12217=x_items; (void)v12217;
const BV v12218=f_arity(v12216, v12217); (void)v12218;
const BV v12219=x_i; (void)v12219;
const BV v12220=bi((int32_t)((uint32_t)v12218.i+(uint32_t)v12219.i)); (void)v12220;
const BV v12221=b_int_to_text(v12220); (void)v12221;
const BV v12222=b_concat(v12215,v12221); (void)v12222;
const BV v12223=bt(");"); (void)v12223;
const BV v12224=b_concat(v12222,v12223); (void)v12224;
const BV v12225=f_lineOut(v12206, v12224); (void)v12225;
const BV v12226=x_variant; (void)v12226;
const BV v12227=b_num("0"); (void)v12227;
const BV v12228=bb(b_cmp(v12226,v12227)>=0); (void)v12228;
if(v12228.i){
const BV v12229=x_e; (void)v12229;
const BV v12230=x_builder; (void)v12230;
const BV v12231=bt(".items[0]=bi("); (void)v12231;
const BV v12232=b_concat(v12230,v12231); (void)v12232;
const BV v12233=x_variant; (void)v12233;
const BV v12234=b_int_to_text(v12233); (void)v12234;
const BV v12235=b_concat(v12232,v12234); (void)v12235;
const BV v12236=bt(");"); (void)v12236;
const BV v12237=b_concat(v12235,v12236); (void)v12237;
const BV v12238=f_lineOut(v12229, v12237); (void)v12238;
}
const BV v12239=x_c; (void)v12239;
const BV v12240=x_items; (void)v12240;
const BV v12241=b_num("0"); (void)v12241;
const BV v12242=f_child(v12239, v12240, v12241); (void)v12242;
BV x_k=v12242; (void)x_k;
for(;;){
const BV v12243=x_k; (void)v12243;
const BV v12244=b_num("0"); (void)v12244;
const BV v12245=bb(b_cmp(v12243,v12244)!=0); (void)v12245;
if(!v12245.i)break;
const BV v12246=x_k; (void)v12246;
BV x_value=v12246; (void)x_value;
const BV v12247=x_fields; (void)v12247;
const BV v12248=b_num("0"); (void)v12248;
const BV v12249=bb(b_cmp(v12247,v12248)!=0); (void)v12249;
if(v12249.i){
const BV v12250=x_c; (void)v12250;
const BV v12251=x_fields; (void)v12251;
const BV v12252=x_c; (void)v12252;
const BV v12253=x_k; (void)v12253;
const BV v12254=f_tag(v12252, v12253); (void)v12254;
const BV v12255=f_fieldIndex(v12250, v12251, v12254); (void)v12255;
x_i=v12255;
const BV v12256=x_c; (void)v12256;
const BV v12257=x_k; (void)v12257;
const BV v12258=b_num("1"); (void)v12258;
const BV v12259=f_child(v12256, v12257, v12258); (void)v12259;
x_value=v12259;
}
const BV v12260=x_e; (void)v12260;
const BV v12261=x_value; (void)v12261;
const BV v12262=f_emitValue(v12260, v12261); (void)v12262;
BV x_item=v12262; (void)x_item;
const BV v12263=x_e; (void)v12263;
const BV v12264=x_builder; (void)v12264;
const BV v12265=bt(".items["); (void)v12265;
const BV v12266=b_concat(v12264,v12265); (void)v12266;
const BV v12267=x_i; (void)v12267;
const BV v12268=b_int_to_text(v12267); (void)v12268;
const BV v12269=b_concat(v12266,v12268); (void)v12269;
const BV v12270=bt("]="); (void)v12270;
const BV v12271=b_concat(v12269,v12270); (void)v12271;
const BV v12272=x_item; (void)v12272;
const BV v12273=b_concat(v12271,v12272); (void)v12273;
const BV v12274=bt(";"); (void)v12274;
const BV v12275=b_concat(v12273,v12274); (void)v12275;
const BV v12276=f_lineOut(v12263, v12275); (void)v12276;
const BV v12277=x_i; (void)v12277;
const BV v12278=b_num("1"); (void)v12278;
const BV v12279=bi((int32_t)((uint32_t)v12277.i+(uint32_t)v12278.i)); (void)v12279;
x_i=v12279;
const BV v12280=x_c; (void)v12280;
const BV v12281=x_k; (void)v12281;
const BV v12282=f_sibling(v12280, v12281); (void)v12282;
x_k=v12282;
}
const BV v12283=x_e; (void)v12283;
const BV v12284=x_builder; (void)v12284;
const BV v12285=f_tempValue(v12283, v12284); (void)v12285;
return v12285;
return bi(0);}
BV f_emitVariant(BV x_e, BV x_callee, BV x_args){
(void)x_e;
(void)x_callee;
(void)x_args;
const BV v12286=x_e; (void)v12286;
const BV v12287=b_field(v12286,0); (void)v12287;
BV x_c=v12287; (void)x_c;
const BV v12288=x_c; (void)v12288;
const BV v12289=x_c; (void)v12289;
const BV v12290=x_callee; (void)v12290;
const BV v12291=b_num("1"); (void)v12291;
const BV v12292=f_child(v12289, v12290, v12291); (void)v12292;
const BV v12293=b_num("1"); (void)v12293;
const BV v12294=f_atom(v12288, v12292, v12293); (void)v12294;
BV x_name=v12294; (void)x_name;
const BV v12295=x_c; (void)v12295;
const BV v12296=bt("enum:"); (void)v12296;
const BV v12297=x_name; (void)v12297;
const BV v12298=b_concat(v12296,v12297); (void)v12298;
const BV v12299=f_number(v12295, v12298); (void)v12299;
BV x_decl=v12299; (void)x_decl;
const BV v12300=x_decl; (void)v12300;
const BV v12301=b_num("0"); (void)v12301;
const BV v12302=bb(b_cmp(v12300,v12301)==0); (void)v12302;
if(v12302.i){
const BV v12303=x_e; (void)v12303;
const BV v12304=bt("method calls"); (void)v12304;
const BV v12305=f_unsupported(v12303, v12304); (void)v12305;
return v12305;
}
const BV v12306=x_c; (void)v12306;
const BV v12307=x_c; (void)v12307;
const BV v12308=x_decl; (void)v12308;
const BV v12309=b_num("2"); (void)v12309;
const BV v12310=f_child(v12307, v12308, v12309); (void)v12310;
const BV v12311=x_c; (void)v12311;
const BV v12312=x_callee; (void)v12312;
const BV v12313=b_num("2"); (void)v12313;
const BV v12314=f_atom(v12311, v12312, v12313); (void)v12314;
const BV v12315=f_fieldIndex(v12306, v12310, v12314); (void)v12315;
BV x_variant=v12315; (void)x_variant;
const BV v12316=x_e; (void)v12316;
const BV v12317=x_args; (void)v12317;
const BV v12318=bt("B_ENUM"); (void)v12318;
const BV v12319=b_num("0"); (void)v12319;
const BV v12320=x_variant; (void)v12320;
const BV v12321=f_emitGroup(v12316, v12317, v12318, v12319, v12320); (void)v12321;
return v12321;
return bi(0);}
BV f_concrete(BV x_e, BV x_n){
(void)x_e;
(void)x_n;
const BV v12322=x_e; (void)v12322;
const BV v12323=b_field(v12322,0); (void)v12323;
const BV v12324=x_n; (void)v12324;
const BV v12325=f_inferred(v12323, v12324); (void)v12325;
BV x_ty=v12325; (void)x_ty;
const BV v12326=x_e; (void)v12326;
const BV v12327=b_field(v12326,4); (void)v12327;
const BV v12328=b_num("0"); (void)v12328;
const BV v12329=bb(b_cmp(v12327,v12328)==0); (void)v12329;
if(v12329.i){
const BV v12330=x_ty; (void)v12330;
return v12330;
}
const BV v12331=x_ty; (void)v12331;
const BV v12332=x_e; (void)v12332;
const BV v12333=b_field(v12332,3); (void)v12333;
const BV v12334=f_subst(v12331, v12333); (void)v12334;
return v12334;
return bi(0);}
BV f_instanceName(BV x_e, BV x_decl, BV x_args){
(void)x_e;
(void)x_decl;
(void)x_args;
const BV v12335=x_e; (void)v12335;
const BV v12336=b_field(v12335,0); (void)v12336;
BV x_c=v12336; (void)x_c;
const BV v12337=x_c; (void)v12337;
const BV v12338=x_decl; (void)v12338;
const BV v12339=b_num("5"); (void)v12339;
const BV v12340=f_child(v12337, v12338, v12339); (void)v12340;
BV x_params=v12340; (void)x_params;
const BV v12341=x_c; (void)v12341;
const BV v12342=x_params; (void)v12342;
const BV v12343=f_arity(v12341, v12342); (void)v12343;
BV x_count=v12343; (void)x_count;
const BV v12344=x_count; (void)v12344;
const BV v12345=b_num("0"); (void)v12345;
const BV v12346=bb(b_cmp(v12344,v12345)==0); (void)v12346;
if(v12346.i){
const BV v12347=bt("f_"); (void)v12347;
const BV v12348=x_c; (void)v12348;
const BV v12349=x_decl; (void)v12349;
const BV v12350=b_num("1"); (void)v12350;
const BV v12351=f_atom(v12348, v12349, v12350); (void)v12351;
const BV v12352=b_concat(v12347,v12351); (void)v12352;
return v12352;
}
const BV v12353=bt("spec:"); (void)v12353;
const BV v12354=x_decl; (void)v12354;
const BV v12355=b_int_to_text(v12354); (void)v12355;
const BV v12356=b_concat(v12353,v12355); (void)v12356;
BV x_key=v12356; (void)x_key;
const BV v12357=b_map(); (void)v12357;
const BV v12358=bt("#"); (void)v12358;
const BV v12359=bt(""); (void)v12359;
b_put(v12357,v12358,v12359);
BV x_types=v12357; (void)x_types;
const BV v12361=b_num("0"); (void)v12361;
const BV v12362=x_count; (void)v12362;
for(int v12360=v12361.i;v12360<v12362.i;v12360++){
BV x_i=bi(v12360); (void)x_i;
const BV v12363=x_c; (void)v12363;
const BV v12364=x_params; (void)v12364;
const BV v12365=x_i; (void)v12365;
const BV v12366=f_atom(v12363, v12364, v12365); (void)v12366;
BV x_param=v12366; (void)x_param;
const BV v12367=x_c; (void)v12367;
const BV v12368=bt("actual:"); (void)v12368;
const BV v12369=x_args; (void)v12369;
const BV v12370=b_int_to_text(v12369); (void)v12370;
const BV v12371=b_concat(v12368,v12370); (void)v12371;
const BV v12372=bt(":"); (void)v12372;
const BV v12373=b_concat(v12371,v12372); (void)v12373;
const BV v12374=x_param; (void)v12374;
const BV v12375=b_concat(v12373,v12374); (void)v12375;
const BV v12376=f_fact(v12367, v12375); (void)v12376;
BV x_actual=v12376; (void)x_actual;
const BV v12377=x_actual; (void)v12377;
const BV v12378=bt(""); (void)v12378;
const BV v12379=bb(b_cmp(v12377,v12378)==0); (void)v12379;
if(v12379.i){
const BV v12380=x_e; (void)v12380;
const BV v12381=bt("unresolved generic parameter "); (void)v12381;
const BV v12382=x_param; (void)v12382;
const BV v12383=b_concat(v12381,v12382); (void)v12383;
const BV v12384=f_unsupported(v12380, v12383); (void)v12384;
return v12384;
}
const BV v12385=x_actual; (void)v12385;
const BV v12386=x_e; (void)v12386;
const BV v12387=b_field(v12386,3); (void)v12387;
const BV v12388=f_subst(v12385, v12387); (void)v12388;
BV x_ty=v12388; (void)x_ty;
const BV v12389=x_ty; (void)v12389;
const BV v12390=b_text_len(v12389); (void)v12390;
const BV v12391=b_num("4096"); (void)v12391;
const BV v12392=bb(b_cmp(v12390,v12391)>0); (void)v12392;
if(v12392.i){
const BV v12393=x_e; (void)v12393;
const BV v12394=bt("excessive generic type size"); (void)v12394;
const BV v12395=f_unsupported(v12393, v12394); (void)v12395;
return v12395;
}
const BV v12396=x_types; (void)v12396;
const BV v12397=x_param; (void)v12397;
const BV v12398=x_ty; (void)v12398;
b_put(v12396,v12397,v12398);
const BV v12399=x_key; (void)v12399;
const BV v12400=bt(":"); (void)v12400;
const BV v12401=b_concat(v12399,v12400); (void)v12401;
const BV v12402=x_ty; (void)v12402;
const BV v12403=b_concat(v12401,v12402); (void)v12403;
x_key=v12403;
}
const BV v12404=x_e; (void)v12404;
const BV v12405=b_field(v12404,2); (void)v12405;
BV x_queue=v12405; (void)x_queue;
const BV v12406=x_queue; (void)v12406;
const BV v12407=x_key; (void)v12407;
const BV v12408=b_map_contains(v12406, v12407); (void)v12408;
const BV v12409=bb(!v12408.i); (void)v12409;
if(v12409.i){
const BV v12410=x_queue; (void)v12410;
const BV v12411=bt("count"); (void)v12411;
const BV v12412=b_at(v12410,v12411); (void)v12412;
const BV v12413=b_num("1"); (void)v12413;
const BV v12414=bi((int32_t)((uint32_t)v12412.i+(uint32_t)v12413.i)); (void)v12414;
BV x_id=v12414; (void)x_id;
const BV v12415=x_id; (void)v12415;
const BV v12416=b_num("1024"); (void)v12416;
const BV v12417=bb(b_cmp(v12415,v12416)>0); (void)v12417;
if(v12417.i){
const BV v12418=x_e; (void)v12418;
const BV v12419=bt("more than 1024 generic instances"); (void)v12419;
const BV v12420=f_unsupported(v12418, v12419); (void)v12420;
return v12420;
}
const BV v12421=x_queue; (void)v12421;
const BV v12422=x_key; (void)v12422;
const BV v12423=x_id; (void)v12423;
b_put(v12421,v12422,v12423);
const BV v12424=x_queue; (void)v12424;
const BV v12425=bt("count"); (void)v12425;
const BV v12426=x_id; (void)v12426;
b_put(v12424,v12425,v12426);
const BV v12427=x_queue; (void)v12427;
const BV v12428=bt("decl:"); (void)v12428;
const BV v12429=x_id; (void)v12429;
const BV v12430=b_int_to_text(v12429); (void)v12430;
const BV v12431=b_concat(v12428,v12430); (void)v12431;
const BV v12432=x_decl; (void)v12432;
b_put(v12427,v12431,v12432);
const BV v12434=b_num("0"); (void)v12434;
const BV v12435=x_count; (void)v12435;
for(int v12433=v12434.i;v12433<v12435.i;v12433++){
BV x_i=bi(v12433); (void)x_i;
const BV v12436=x_c; (void)v12436;
const BV v12437=x_params; (void)v12437;
const BV v12438=x_i; (void)v12438;
const BV v12439=f_atom(v12436, v12437, v12438); (void)v12439;
BV x_param=v12439; (void)x_param;
const BV v12440=x_c; (void)v12440;
const BV v12441=bt("inst:"); (void)v12441;
const BV v12442=x_id; (void)v12442;
const BV v12443=b_int_to_text(v12442); (void)v12443;
const BV v12444=b_concat(v12441,v12443); (void)v12444;
const BV v12445=bt(":"); (void)v12445;
const BV v12446=b_concat(v12444,v12445); (void)v12446;
const BV v12447=x_param; (void)v12447;
const BV v12448=b_concat(v12446,v12447); (void)v12448;
const BV v12449=x_types; (void)v12449;
const BV v12450=x_param; (void)v12450;
const BV v12451=b_at(v12449,v12450); (void)v12451;
const BV v12452=f_save(v12440, v12448, v12451); (void)v12452;
}
}
const BV v12453=bt("g_"); (void)v12453;
const BV v12454=x_queue; (void)v12454;
const BV v12455=x_key; (void)v12455;
const BV v12456=b_at(v12454,v12455); (void)v12456;
const BV v12457=b_int_to_text(v12456); (void)v12457;
const BV v12458=b_concat(v12453,v12457); (void)v12458;
const BV v12459=bt("_"); (void)v12459;
const BV v12460=b_concat(v12458,v12459); (void)v12460;
const BV v12461=x_c; (void)v12461;
const BV v12462=x_decl; (void)v12462;
const BV v12463=b_num("1"); (void)v12463;
const BV v12464=f_atom(v12461, v12462, v12463); (void)v12464;
const BV v12465=b_concat(v12460,v12464); (void)v12465;
return v12465;
return bi(0);}
BV f_emitCall(BV x_e, BV x_callee, BV x_args){
(void)x_e;
(void)x_callee;
(void)x_args;
const BV v12466=x_e; (void)v12466;
const BV v12467=b_field(v12466,0); (void)v12467;
BV x_c=v12467; (void)x_c;
const BV v12468=x_c; (void)v12468;
const BV v12469=x_callee; (void)v12469;
const BV v12470=f_tag(v12468, v12469); (void)v12470;
const BV v12471=bt("FieldExpr"); (void)v12471;
const BV v12472=bb(b_cmp(v12470,v12471)==0); (void)v12472;
if(v12472.i){
const BV v12473=x_e; (void)v12473;
const BV v12474=x_callee; (void)v12474;
const BV v12475=x_args; (void)v12475;
const BV v12476=f_emitVariant(v12473, v12474, v12475); (void)v12476;
return v12476;
}
const BV v12477=x_c; (void)v12477;
const BV v12478=x_callee; (void)v12478;
const BV v12479=b_num("1"); (void)v12479;
const BV v12480=f_atom(v12477, v12478, v12479); (void)v12480;
BV x_name=v12480; (void)x_name;
const BV v12481=bt("f_"); (void)v12481;
const BV v12482=x_name; (void)v12482;
const BV v12483=b_concat(v12481,v12482); (void)v12483;
BV x_target=v12483; (void)x_target;
const BV v12484=x_name; (void)v12484;
const BV v12485=f_intrinsic(v12484); (void)v12485;
const BV v12486=bt(""); (void)v12486;
const BV v12487=bb(b_cmp(v12485,v12486)!=0); (void)v12487;
if(v12487.i){
const BV v12488=bt(" print len some none ok err is_ok is_some unwrap file_cap read_file write_file program_args int_to_text text_len text_byte_at text_contains text_slice bytes_from_text bytes_at bytes_len bytes_slice text_from_utf8 map_get map_contains "); (void)v12488;
const BV v12489=bt(" "); (void)v12489;
const BV v12490=x_name; (void)v12490;
const BV v12491=b_concat(v12489,v12490); (void)v12491;
const BV v12492=bt(" "); (void)v12492;
const BV v12493=b_concat(v12491,v12492); (void)v12493;
const BV v12494=b_text_contains(v12488, v12493); (void)v12494;
const BV v12495=bb(!v12494.i); (void)v12495;
if(v12495.i){
const BV v12496=x_e; (void)v12496;
const BV v12497=bt("builtin "); (void)v12497;
const BV v12498=x_name; (void)v12498;
const BV v12499=b_concat(v12497,v12498); (void)v12499;
const BV v12500=f_unsupported(v12496, v12499); (void)v12500;
return v12500;
}
const BV v12501=bt("b_"); (void)v12501;
const BV v12502=x_name; (void)v12502;
const BV v12503=b_concat(v12501,v12502); (void)v12503;
x_target=v12503;
}else{
const BV v12504=x_c; (void)v12504;
const BV v12505=x_callee; (void)v12505;
const BV v12506=f_tag(v12504, v12505); (void)v12506;
const BV v12507=bt("NameExpr"); (void)v12507;
const BV v12508=bb(b_cmp(v12506,v12507)!=0); (void)v12508;
BV v12509=v12508;
if(!v12508.i){
const BV v12510=x_c; (void)v12510;
const BV v12511=bt("fn:"); (void)v12511;
const BV v12512=x_name; (void)v12512;
const BV v12513=b_concat(v12511,v12512); (void)v12513;
const BV v12514=f_number(v12510, v12513); (void)v12514;
const BV v12515=b_num("0"); (void)v12515;
const BV v12516=bb(b_cmp(v12514,v12515)==0); (void)v12516;
v12509=v12516;}
const BV v12517=v12509; (void)v12517;
if(v12517.i){
const BV v12518=x_e; (void)v12518;
const BV v12519=bt("indirect call"); (void)v12519;
const BV v12520=f_unsupported(v12518, v12519); (void)v12520;
return v12520;
}else{
const BV v12521=x_e; (void)v12521;
const BV v12522=x_c; (void)v12522;
const BV v12523=bt("fn:"); (void)v12523;
const BV v12524=x_name; (void)v12524;
const BV v12525=b_concat(v12523,v12524); (void)v12525;
const BV v12526=f_number(v12522, v12525); (void)v12526;
const BV v12527=x_args; (void)v12527;
const BV v12528=f_instanceName(v12521, v12526, v12527); (void)v12528;
x_target=v12528;
}
}
const BV v12529=bt(""); (void)v12529;
BV x_values=v12529; (void)x_values;
const BV v12530=x_c; (void)v12530;
const BV v12531=x_args; (void)v12531;
const BV v12532=b_num("0"); (void)v12532;
const BV v12533=f_child(v12530, v12531, v12532); (void)v12533;
BV x_k=v12533; (void)x_k;
for(;;){
const BV v12534=x_k; (void)v12534;
const BV v12535=b_num("0"); (void)v12535;
const BV v12536=bb(b_cmp(v12534,v12535)!=0); (void)v12536;
if(!v12536.i)break;
const BV v12537=x_name; (void)v12537;
const BV v12538=bt("print"); (void)v12538;
const BV v12539=bb(b_cmp(v12537,v12538)==0); (void)v12539;
if(v12539.i){
const BV v12540=x_e; (void)v12540;
const BV v12541=x_k; (void)v12541;
const BV v12542=f_concrete(v12540, v12541); (void)v12542;
BV x_ty=v12542; (void)x_ty;
const BV v12543=x_ty; (void)v12543;
const BV v12544=bt("Int32"); (void)v12544;
const BV v12545=bb(b_cmp(v12543,v12544)!=0); (void)v12545;
BV v12546=v12545;
if(v12545.i){
const BV v12547=x_ty; (void)v12547;
const BV v12548=bt("Bool"); (void)v12548;
const BV v12549=bb(b_cmp(v12547,v12548)!=0); (void)v12549;
v12546=v12549;}
const BV v12550=v12546; (void)v12550;
BV v12551=v12550;
if(v12550.i){
const BV v12552=x_ty; (void)v12552;
const BV v12553=bt("Text"); (void)v12553;
const BV v12554=bb(b_cmp(v12552,v12553)!=0); (void)v12554;
v12551=v12554;}
const BV v12555=v12551; (void)v12555;
if(v12555.i){
const BV v12556=x_e; (void)v12556;
const BV v12557=bt("print of "); (void)v12557;
const BV v12558=x_ty; (void)v12558;
const BV v12559=b_concat(v12557,v12558); (void)v12559;
const BV v12560=f_unsupported(v12556, v12559); (void)v12560;
return v12560;
}
}
const BV v12561=x_values; (void)v12561;
const BV v12562=x_e; (void)v12562;
const BV v12563=x_k; (void)v12563;
const BV v12564=f_emitValue(v12562, v12563); (void)v12564;
const BV v12565=f_appendType(v12561, v12564); (void)v12565;
x_values=v12565;
const BV v12566=x_c; (void)v12566;
const BV v12567=x_k; (void)v12567;
const BV v12568=f_sibling(v12566, v12567); (void)v12568;
x_k=v12568;
}
const BV v12569=x_e; (void)v12569;
const BV v12570=x_target; (void)v12570;
const BV v12571=bt("("); (void)v12571;
const BV v12572=b_concat(v12570,v12571); (void)v12572;
const BV v12573=x_values; (void)v12573;
const BV v12574=b_concat(v12572,v12573); (void)v12574;
const BV v12575=bt(")"); (void)v12575;
const BV v12576=b_concat(v12574,v12575); (void)v12576;
const BV v12577=f_tempValue(v12569, v12576); (void)v12577;
return v12577;
return bi(0);}
BV f_literalC(BV x_word){
(void)x_word;
const BV v12578=bt("\""); (void)v12578;
BV x_out=v12578; (void)x_out;
const BV v12579=b_num("1"); (void)v12579;
BV x_begin=v12579; (void)x_begin;
const BV v12580=b_num("1"); (void)v12580;
BV x_i=v12580; (void)x_i;
for(;;){
const BV v12581=x_i; (void)v12581;
const BV v12582=x_word; (void)v12582;
const BV v12583=b_text_len(v12582); (void)v12583;
const BV v12584=b_num("1"); (void)v12584;
const BV v12585=bi((int32_t)((uint32_t)v12583.i-(uint32_t)v12584.i)); (void)v12585;
const BV v12586=bb(b_cmp(v12581,v12585)<0); (void)v12586;
if(!v12586.i)break;
const BV v12587=x_word; (void)v12587;
const BV v12588=x_i; (void)v12588;
const BV v12589=b_text_byte_at(v12587, v12588); (void)v12589;
BV x_b=v12589; (void)x_b;
const BV v12590=x_b; (void)v12590;
const BV v12591=b_num("92"); (void)v12591;
const BV v12592=bb(b_cmp(v12590,v12591)==0); (void)v12592;
if(v12592.i){
const BV v12593=x_word; (void)v12593;
const BV v12594=x_i; (void)v12594;
const BV v12595=b_num("1"); (void)v12595;
const BV v12596=bi((int32_t)((uint32_t)v12594.i+(uint32_t)v12595.i)); (void)v12596;
const BV v12597=b_text_byte_at(v12593, v12596); (void)v12597;
BV x_esc=v12597; (void)x_esc;
const BV v12598=x_esc; (void)v12598;
const BV v12599=b_num("110"); (void)v12599;
const BV v12600=bb(b_cmp(v12598,v12599)!=0); (void)v12600;
BV v12601=v12600;
if(v12600.i){
const BV v12602=x_esc; (void)v12602;
const BV v12603=b_num("116"); (void)v12603;
const BV v12604=bb(b_cmp(v12602,v12603)!=0); (void)v12604;
v12601=v12604;}
const BV v12605=v12601; (void)v12605;
BV v12606=v12605;
if(v12605.i){
const BV v12607=x_esc; (void)v12607;
const BV v12608=b_num("114"); (void)v12608;
const BV v12609=bb(b_cmp(v12607,v12608)!=0); (void)v12609;
v12606=v12609;}
const BV v12610=v12606; (void)v12610;
BV v12611=v12610;
if(v12610.i){
const BV v12612=x_esc; (void)v12612;
const BV v12613=b_num("34"); (void)v12613;
const BV v12614=bb(b_cmp(v12612,v12613)!=0); (void)v12614;
v12611=v12614;}
const BV v12615=v12611; (void)v12615;
BV v12616=v12615;
if(v12615.i){
const BV v12617=x_esc; (void)v12617;
const BV v12618=b_num("92"); (void)v12618;
const BV v12619=bb(b_cmp(v12617,v12618)!=0); (void)v12619;
v12616=v12619;}
const BV v12620=v12616; (void)v12620;
BV v12621=v12620;
if(v12620.i){
const BV v12622=x_esc; (void)v12622;
const BV v12623=b_num("63"); (void)v12623;
const BV v12624=bb(b_cmp(v12622,v12623)!=0); (void)v12624;
v12621=v12624;}
const BV v12625=v12621; (void)v12625;
if(v12625.i){
const BV v12626=x_out; (void)v12626;
const BV v12627=x_word; (void)v12627;
const BV v12628=x_begin; (void)v12628;
const BV v12629=x_i; (void)v12629;
const BV v12630=b_text_slice(v12627, v12628, v12629); (void)v12630;
const BV v12631=b_concat(v12626,v12630); (void)v12631;
x_out=v12631;
const BV v12632=x_i; (void)v12632;
const BV v12633=b_num("1"); (void)v12633;
const BV v12634=bi((int32_t)((uint32_t)v12632.i+(uint32_t)v12633.i)); (void)v12634;
x_begin=v12634;
}
const BV v12635=x_i; (void)v12635;
const BV v12636=b_num("1"); (void)v12636;
const BV v12637=bi((int32_t)((uint32_t)v12635.i+(uint32_t)v12636.i)); (void)v12637;
x_i=v12637;
}else{
const BV v12638=x_b; (void)v12638;
const BV v12639=b_num("63"); (void)v12639;
const BV v12640=bb(b_cmp(v12638,v12639)==0); (void)v12640;
if(v12640.i){
const BV v12641=x_out; (void)v12641;
const BV v12642=x_word; (void)v12642;
const BV v12643=x_begin; (void)v12643;
const BV v12644=x_i; (void)v12644;
const BV v12645=b_text_slice(v12642, v12643, v12644); (void)v12645;
const BV v12646=b_concat(v12641,v12645); (void)v12646;
const BV v12647=bt("\\\?"); (void)v12647;
const BV v12648=b_concat(v12646,v12647); (void)v12648;
x_out=v12648;
const BV v12649=x_i; (void)v12649;
const BV v12650=b_num("1"); (void)v12650;
const BV v12651=bi((int32_t)((uint32_t)v12649.i+(uint32_t)v12650.i)); (void)v12651;
x_begin=v12651;
}
}
const BV v12652=x_i; (void)v12652;
const BV v12653=b_num("1"); (void)v12653;
const BV v12654=bi((int32_t)((uint32_t)v12652.i+(uint32_t)v12653.i)); (void)v12654;
x_i=v12654;
}
const BV v12655=x_out; (void)v12655;
const BV v12656=x_word; (void)v12656;
const BV v12657=x_begin; (void)v12657;
const BV v12658=x_word; (void)v12658;
const BV v12659=b_text_len(v12658); (void)v12659;
const BV v12660=b_text_slice(v12656, v12657, v12659); (void)v12660;
const BV v12661=b_concat(v12655,v12660); (void)v12661;
return v12661;
return bi(0);}
BV f_emitValue(BV x_e, BV x_n){
(void)x_e;
(void)x_n;
const BV v12662=x_e; (void)v12662;
const BV v12663=b_field(v12662,0); (void)v12663;
BV x_c=v12663; (void)x_c;
const BV v12664=x_c; (void)v12664;
const BV v12665=b_field(v12664,3); (void)v12665;
const BV v12666=bt("!"); (void)v12666;
const BV v12667=b_at(v12665,v12666); (void)v12667;
const BV v12668=bt(""); (void)v12668;
const BV v12669=bb(b_cmp(v12667,v12668)!=0); (void)v12669;
BV v12670=v12669;
if(!v12669.i){
const BV v12671=x_c; (void)v12671;
const BV v12672=b_field(v12671,0); (void)v12672;
const BV v12673=x_n; (void)v12673;
const BV v12674=b_at(v12672,v12673); (void)v12674;
const BV v12675=bt("~"); (void)v12675;
const BV v12676=bb(b_cmp(v12674,v12675)==0); (void)v12676;
v12670=v12676;}
const BV v12677=v12670; (void)v12677;
if(v12677.i){
const BV v12678=bt("bi(0)"); (void)v12678;
return v12678;
}
const BV v12679=x_c; (void)v12679;
const BV v12680=x_n; (void)v12680;
const BV v12681=f_tag(v12679, v12680); (void)v12681;
BV x_kind=v12681; (void)x_kind;
const BV v12682=x_c; (void)v12682;
const BV v12683=x_n; (void)v12683;
const BV v12684=b_num("1"); (void)v12684;
const BV v12685=f_child(v12682, v12683, v12684); (void)v12685;
BV x_a=v12685; (void)x_a;
const BV v12686=x_c; (void)v12686;
const BV v12687=x_n; (void)v12687;
const BV v12688=b_num("2"); (void)v12688;
const BV v12689=f_child(v12686, v12687, v12688); (void)v12689;
BV x_b=v12689; (void)x_b;
const BV v12690=x_c; (void)v12690;
const BV v12691=b_field(v12690,0); (void)v12691;
const BV v12692=x_a; (void)v12692;
const BV v12693=b_at(v12691,v12692); (void)v12693;
BV x_word=v12693; (void)x_word;
const BV v12694=x_e; (void)v12694;
const BV v12695=x_n; (void)v12695;
const BV v12696=f_concrete(v12694, v12695); (void)v12696;
const BV v12697=f_baseType(v12696); (void)v12697;
BV x_ty=v12697; (void)x_ty;
const BV v12698=x_ty; (void)v12698;
const BV v12699=bt("UInt8"); (void)v12699;
const BV v12700=bb(b_cmp(v12698,v12699)==0); (void)v12700;
BV v12701=v12700;
if(!v12700.i){
const BV v12702=x_ty; (void)v12702;
const BV v12703=bt("UInt16"); (void)v12703;
const BV v12704=bb(b_cmp(v12702,v12703)==0); (void)v12704;
v12701=v12704;}
const BV v12705=v12701; (void)v12705;
BV v12706=v12705;
if(!v12705.i){
const BV v12707=x_ty; (void)v12707;
const BV v12708=bt("UInt32"); (void)v12708;
const BV v12709=bb(b_cmp(v12707,v12708)==0); (void)v12709;
v12706=v12709;}
const BV v12710=v12706; (void)v12710;
BV v12711=v12710;
if(!v12710.i){
const BV v12712=x_ty; (void)v12712;
const BV v12713=bt("UInt64"); (void)v12713;
const BV v12714=bb(b_cmp(v12712,v12713)==0); (void)v12714;
v12711=v12714;}
const BV v12715=v12711; (void)v12715;
BV v12716=v12715;
if(!v12715.i){
const BV v12717=x_ty; (void)v12717;
const BV v12718=bt("Float64"); (void)v12718;
const BV v12719=bb(b_cmp(v12717,v12718)==0); (void)v12719;
v12716=v12719;}
const BV v12720=v12716; (void)v12720;
BV v12721=v12720;
if(!v12720.i){
const BV v12722=x_ty; (void)v12722;
const BV v12723=bt("Char"); (void)v12723;
const BV v12724=bb(b_cmp(v12722,v12723)==0); (void)v12724;
v12721=v12724;}
const BV v12725=v12721; (void)v12725;
if(v12725.i){
const BV v12726=x_e; (void)v12726;
const BV v12727=x_ty; (void)v12727;
const BV v12728=f_unsupported(v12726, v12727); (void)v12728;
return v12728;
}
const BV v12729=x_kind; (void)v12729;
const BV v12730=bt("IntLiteral"); (void)v12730;
const BV v12731=bb(b_cmp(v12729,v12730)==0); (void)v12731;
if(v12731.i){
const BV v12732=x_e; (void)v12732;
const BV v12733=bt("b_num(\""); (void)v12733;
const BV v12734=x_word; (void)v12734;
const BV v12735=b_concat(v12733,v12734); (void)v12735;
const BV v12736=bt("\")"); (void)v12736;
const BV v12737=b_concat(v12735,v12736); (void)v12737;
const BV v12738=f_tempValue(v12732, v12737); (void)v12738;
return v12738;
}
const BV v12739=x_kind; (void)v12739;
const BV v12740=bt("StringLiteral"); (void)v12740;
const BV v12741=bb(b_cmp(v12739,v12740)==0); (void)v12741;
if(v12741.i){
const BV v12742=x_word; (void)v12742;
const BV v12743=bt("\n"); (void)v12743;
const BV v12744=b_text_contains(v12742, v12743); (void)v12744;
BV v12745=v12744;
if(!v12744.i){
const BV v12746=x_word; (void)v12746;
const BV v12747=bt("\r"); (void)v12747;
const BV v12748=b_text_contains(v12746, v12747); (void)v12748;
v12745=v12748;}
const BV v12749=v12745; (void)v12749;
if(v12749.i){
const BV v12750=x_e; (void)v12750;
const BV v12751=bt("multiline literal"); (void)v12751;
const BV v12752=f_unsupported(v12750, v12751); (void)v12752;
return v12752;
}
const BV v12753=x_e; (void)v12753;
const BV v12754=bt("bt("); (void)v12754;
const BV v12755=x_word; (void)v12755;
const BV v12756=f_literalC(v12755); (void)v12756;
const BV v12757=b_concat(v12754,v12756); (void)v12757;
const BV v12758=bt(")"); (void)v12758;
const BV v12759=b_concat(v12757,v12758); (void)v12759;
const BV v12760=f_tempValue(v12753, v12759); (void)v12760;
return v12760;
}
const BV v12761=x_kind; (void)v12761;
const BV v12762=bt("BoolLiteral"); (void)v12762;
const BV v12763=bb(b_cmp(v12761,v12762)==0); (void)v12763;
if(v12763.i){
const BV v12764=x_word; (void)v12764;
const BV v12765=bt("true"); (void)v12765;
const BV v12766=bb(b_cmp(v12764,v12765)==0); (void)v12766;
if(v12766.i){
const BV v12767=x_e; (void)v12767;
const BV v12768=bt("bb(1)"); (void)v12768;
const BV v12769=f_tempValue(v12767, v12768); (void)v12769;
return v12769;
}
const BV v12770=x_e; (void)v12770;
const BV v12771=bt("bb(0)"); (void)v12771;
const BV v12772=f_tempValue(v12770, v12771); (void)v12772;
return v12772;
}
const BV v12773=x_kind; (void)v12773;
const BV v12774=bt("NameExpr"); (void)v12774;
const BV v12775=bb(b_cmp(v12773,v12774)==0); (void)v12775;
if(v12775.i){
const BV v12776=x_e; (void)v12776;
const BV v12777=x_e; (void)v12777;
const BV v12778=x_word; (void)v12778;
const BV v12779=f_bindingRead(v12777, v12778); (void)v12779;
const BV v12780=f_tempValue(v12776, v12779); (void)v12780;
return v12780;
}
const BV v12781=x_kind; (void)v12781;
const BV v12782=bt("BorrowExpr"); (void)v12782;
const BV v12783=bb(b_cmp(v12781,v12782)==0); (void)v12783;
if(v12783.i){
const BV v12784=bt("0"); (void)v12784;
BV x_mode=v12784; (void)x_mode;
const BV v12785=x_c; (void)v12785;
const BV v12786=b_field(v12785,0); (void)v12786;
const BV v12787=x_b; (void)v12787;
const BV v12788=b_at(v12786,v12787); (void)v12788;
const BV v12789=bt("true"); (void)v12789;
const BV v12790=bb(b_cmp(v12788,v12789)==0); (void)v12790;
if(v12790.i){
const BV v12791=bt("1"); (void)v12791;
x_mode=v12791;
}
const BV v12792=x_e; (void)v12792;
const BV v12793=x_a; (void)v12793;
const BV v12794=x_mode; (void)v12794;
const BV v12795=f_emitAddress(v12792, v12793, v12794); (void)v12795;
return v12795;
}
const BV v12796=x_kind; (void)v12796;
const BV v12797=bt("DerefExpr"); (void)v12797;
const BV v12798=bb(b_cmp(v12796,v12797)==0); (void)v12798;
if(v12798.i){
const BV v12799=x_e; (void)v12799;
const BV v12800=x_a; (void)v12800;
const BV v12801=f_emitValue(v12799, v12800); (void)v12801;
BV x_operand=v12801; (void)x_operand;
const BV v12802=x_e; (void)v12802;
const BV v12803=bt("b_load("); (void)v12803;
const BV v12804=x_operand; (void)v12804;
const BV v12805=b_concat(v12803,v12804); (void)v12805;
const BV v12806=bt(")"); (void)v12806;
const BV v12807=b_concat(v12805,v12806); (void)v12807;
const BV v12808=f_tempValue(v12802, v12807); (void)v12808;
return v12808;
}
const BV v12809=x_kind; (void)v12809;
const BV v12810=bt("CallExpr"); (void)v12810;
const BV v12811=bb(b_cmp(v12809,v12810)==0); (void)v12811;
if(v12811.i){
const BV v12812=x_e; (void)v12812;
const BV v12813=x_a; (void)v12813;
const BV v12814=x_b; (void)v12814;
const BV v12815=f_emitCall(v12812, v12813, v12814); (void)v12815;
return v12815;
}
const BV v12816=x_kind; (void)v12816;
const BV v12817=bt("BinaryExpr"); (void)v12817;
const BV v12818=bb(b_cmp(v12816,v12817)==0); (void)v12818;
if(v12818.i){
const BV v12819=x_e; (void)v12819;
const BV v12820=x_n; (void)v12820;
const BV v12821=f_emitBinary(v12819, v12820); (void)v12821;
return v12821;
}
const BV v12822=x_kind; (void)v12822;
const BV v12823=bt("UnaryExpr"); (void)v12823;
const BV v12824=bb(b_cmp(v12822,v12823)==0); (void)v12824;
if(v12824.i){
const BV v12825=x_e; (void)v12825;
const BV v12826=x_b; (void)v12826;
const BV v12827=f_emitValue(v12825, v12826); (void)v12827;
BV x_operand=v12827; (void)x_operand;
const BV v12828=x_word; (void)v12828;
const BV v12829=bt("!"); (void)v12829;
const BV v12830=bb(b_cmp(v12828,v12829)==0); (void)v12830;
if(v12830.i){
const BV v12831=x_e; (void)v12831;
const BV v12832=bt("bb(!"); (void)v12832;
const BV v12833=x_operand; (void)v12833;
const BV v12834=b_concat(v12832,v12833); (void)v12834;
const BV v12835=bt(".i)"); (void)v12835;
const BV v12836=b_concat(v12834,v12835); (void)v12836;
const BV v12837=f_tempValue(v12831, v12836); (void)v12837;
return v12837;
}
const BV v12838=x_e; (void)v12838;
const BV v12839=bt("bi((int32_t)(0u-(uint32_t)"); (void)v12839;
const BV v12840=x_operand; (void)v12840;
const BV v12841=b_concat(v12839,v12840); (void)v12841;
const BV v12842=bt(".i))"); (void)v12842;
const BV v12843=b_concat(v12841,v12842); (void)v12843;
const BV v12844=f_tempValue(v12838, v12843); (void)v12844;
return v12844;
}
const BV v12845=x_kind; (void)v12845;
const BV v12846=bt("FieldExpr"); (void)v12846;
const BV v12847=bb(b_cmp(v12845,v12846)==0); (void)v12847;
if(v12847.i){
const BV v12848=x_c; (void)v12848;
const BV v12849=x_a; (void)v12849;
const BV v12850=f_tag(v12848, v12849); (void)v12850;
const BV v12851=bt("NameExpr"); (void)v12851;
const BV v12852=bb(b_cmp(v12850,v12851)==0); (void)v12852;
BV v12853=v12852;
if(v12852.i){
const BV v12854=x_c; (void)v12854;
const BV v12855=bt("enum:"); (void)v12855;
const BV v12856=x_c; (void)v12856;
const BV v12857=x_a; (void)v12857;
const BV v12858=b_num("1"); (void)v12858;
const BV v12859=f_atom(v12856, v12857, v12858); (void)v12859;
const BV v12860=b_concat(v12855,v12859); (void)v12860;
const BV v12861=f_number(v12854, v12860); (void)v12861;
const BV v12862=b_num("0"); (void)v12862;
const BV v12863=bb(b_cmp(v12861,v12862)!=0); (void)v12863;
v12853=v12863;}
const BV v12864=v12853; (void)v12864;
if(v12864.i){
const BV v12865=x_e; (void)v12865;
const BV v12866=x_n; (void)v12866;
const BV v12867=b_num("0"); (void)v12867;
const BV v12868=f_emitVariant(v12865, v12866, v12867); (void)v12868;
return v12868;
}
const BV v12869=x_e; (void)v12869;
const BV v12870=x_a; (void)v12870;
const BV v12871=f_emitObject(v12869, v12870); (void)v12871;
BV x_obj=v12871; (void)x_obj;
const BV v12872=x_e; (void)v12872;
const BV v12873=bt("b_field("); (void)v12873;
const BV v12874=x_obj; (void)v12874;
const BV v12875=b_concat(v12873,v12874); (void)v12875;
const BV v12876=bt(","); (void)v12876;
const BV v12877=b_concat(v12875,v12876); (void)v12877;
const BV v12878=x_e; (void)v12878;
const BV v12879=x_a; (void)v12879;
const BV v12880=x_c; (void)v12880;
const BV v12881=b_field(v12880,0); (void)v12881;
const BV v12882=x_b; (void)v12882;
const BV v12883=b_at(v12881,v12882); (void)v12883;
const BV v12884=f_projection(v12878, v12879, v12883); (void)v12884;
const BV v12885=b_concat(v12877,v12884); (void)v12885;
const BV v12886=bt(")"); (void)v12886;
const BV v12887=b_concat(v12885,v12886); (void)v12887;
const BV v12888=f_tempValue(v12872, v12887); (void)v12888;
return v12888;
}
const BV v12889=x_kind; (void)v12889;
const BV v12890=bt("IndexExpr"); (void)v12890;
const BV v12891=bb(b_cmp(v12889,v12890)==0); (void)v12891;
if(v12891.i){
const BV v12892=x_e; (void)v12892;
const BV v12893=x_a; (void)v12893;
const BV v12894=f_emitObject(v12892, v12893); (void)v12894;
BV x_obj=v12894; (void)x_obj;
const BV v12895=x_e; (void)v12895;
const BV v12896=x_b; (void)v12896;
const BV v12897=f_emitValue(v12895, v12896); (void)v12897;
BV x_index=v12897; (void)x_index;
const BV v12898=x_e; (void)v12898;
const BV v12899=bt("b_at("); (void)v12899;
const BV v12900=x_obj; (void)v12900;
const BV v12901=b_concat(v12899,v12900); (void)v12901;
const BV v12902=bt(","); (void)v12902;
const BV v12903=b_concat(v12901,v12902); (void)v12903;
const BV v12904=x_index; (void)v12904;
const BV v12905=b_concat(v12903,v12904); (void)v12905;
const BV v12906=bt(")"); (void)v12906;
const BV v12907=b_concat(v12905,v12906); (void)v12907;
const BV v12908=f_tempValue(v12898, v12907); (void)v12908;
return v12908;
}
const BV v12909=x_kind; (void)v12909;
const BV v12910=bt("ArrayLiteral"); (void)v12910;
const BV v12911=bb(b_cmp(v12909,v12910)==0); (void)v12911;
if(v12911.i){
const BV v12912=x_e; (void)v12912;
const BV v12913=x_a; (void)v12913;
const BV v12914=bt("B_ARRAY"); (void)v12914;
const BV v12915=b_num("0"); (void)v12915;
const BV v12916=b_num("1"); (void)v12916;
const BV v12917=bi((int32_t)(0u-(uint32_t)v12916.i)); (void)v12917;
const BV v12918=f_emitGroup(v12912, v12913, v12914, v12915, v12917); (void)v12918;
return v12918;
}
const BV v12919=x_kind; (void)v12919;
const BV v12920=bt("RecordLiteral"); (void)v12920;
const BV v12921=bb(b_cmp(v12919,v12920)==0); (void)v12921;
if(v12921.i){
const BV v12922=x_c; (void)v12922;
const BV v12923=bt("record:"); (void)v12923;
const BV v12924=x_word; (void)v12924;
const BV v12925=b_concat(v12923,v12924); (void)v12925;
const BV v12926=f_number(v12922, v12925); (void)v12926;
BV x_decl=v12926; (void)x_decl;
const BV v12927=x_e; (void)v12927;
const BV v12928=x_b; (void)v12928;
const BV v12929=bt("B_RECORD"); (void)v12929;
const BV v12930=x_c; (void)v12930;
const BV v12931=x_decl; (void)v12931;
const BV v12932=b_num("2"); (void)v12932;
const BV v12933=f_child(v12930, v12931, v12932); (void)v12933;
const BV v12934=b_num("1"); (void)v12934;
const BV v12935=bi((int32_t)(0u-(uint32_t)v12934.i)); (void)v12935;
const BV v12936=f_emitGroup(v12927, v12928, v12929, v12933, v12935); (void)v12936;
return v12936;
}
const BV v12937=x_kind; (void)v12937;
const BV v12938=bt("MapLiteral"); (void)v12938;
const BV v12939=bb(b_cmp(v12937,v12938)==0); (void)v12939;
if(v12939.i){
const BV v12940=x_e; (void)v12940;
const BV v12941=x_n; (void)v12941;
const BV v12942=f_concrete(v12940, v12941); (void)v12942;
const BV v12943=b_num("0"); (void)v12943;
const BV v12944=f_typeArg(v12942, v12943); (void)v12944;
BV x_keyType=v12944; (void)x_keyType;
const BV v12945=x_keyType; (void)v12945;
const BV v12946=bt("Text"); (void)v12946;
const BV v12947=bb(b_cmp(v12945,v12946)!=0); (void)v12947;
BV v12948=v12947;
if(v12947.i){
const BV v12949=x_keyType; (void)v12949;
const BV v12950=bt("Int32"); (void)v12950;
const BV v12951=bb(b_cmp(v12949,v12950)!=0); (void)v12951;
v12948=v12951;}
const BV v12952=v12948; (void)v12952;
BV v12953=v12952;
if(v12952.i){
const BV v12954=x_keyType; (void)v12954;
const BV v12955=bt("Bool"); (void)v12955;
const BV v12956=bb(b_cmp(v12954,v12955)!=0); (void)v12956;
v12953=v12956;}
const BV v12957=v12953; (void)v12957;
BV v12958=v12957;
if(v12957.i){
const BV v12959=x_keyType; (void)v12959;
const BV v12960=bt("Any"); (void)v12960;
const BV v12961=bb(b_cmp(v12959,v12960)!=0); (void)v12961;
v12958=v12961;}
const BV v12962=v12958; (void)v12962;
if(v12962.i){
const BV v12963=x_e; (void)v12963;
const BV v12964=bt("map key "); (void)v12964;
const BV v12965=x_keyType; (void)v12965;
const BV v12966=b_concat(v12964,v12965); (void)v12966;
const BV v12967=f_unsupported(v12963, v12966); (void)v12967;
return v12967;
}
const BV v12968=x_e; (void)v12968;
const BV v12969=bt("b_map()"); (void)v12969;
const BV v12970=f_tempValue(v12968, v12969); (void)v12970;
BV x_obj=v12970; (void)x_obj;
const BV v12971=x_c; (void)v12971;
const BV v12972=x_a; (void)v12972;
const BV v12973=b_num("0"); (void)v12973;
const BV v12974=f_child(v12971, v12972, v12973); (void)v12974;
BV x_k=v12974; (void)x_k;
for(;;){
const BV v12975=x_k; (void)v12975;
const BV v12976=b_num("0"); (void)v12976;
const BV v12977=bb(b_cmp(v12975,v12976)!=0); (void)v12977;
if(!v12977.i)break;
const BV v12978=x_e; (void)v12978;
const BV v12979=x_c; (void)v12979;
const BV v12980=x_k; (void)v12980;
const BV v12981=b_num("0"); (void)v12981;
const BV v12982=f_child(v12979, v12980, v12981); (void)v12982;
const BV v12983=f_emitValue(v12978, v12982); (void)v12983;
BV x_key=v12983; (void)x_key;
const BV v12984=x_e; (void)v12984;
const BV v12985=x_c; (void)v12985;
const BV v12986=x_k; (void)v12986;
const BV v12987=b_num("1"); (void)v12987;
const BV v12988=f_child(v12985, v12986, v12987); (void)v12988;
const BV v12989=f_emitValue(v12984, v12988); (void)v12989;
BV x_value=v12989; (void)x_value;
const BV v12990=x_e; (void)v12990;
const BV v12991=bt("b_put("); (void)v12991;
const BV v12992=x_obj; (void)v12992;
const BV v12993=b_concat(v12991,v12992); (void)v12993;
const BV v12994=bt(","); (void)v12994;
const BV v12995=b_concat(v12993,v12994); (void)v12995;
const BV v12996=x_key; (void)v12996;
const BV v12997=b_concat(v12995,v12996); (void)v12997;
const BV v12998=bt(","); (void)v12998;
const BV v12999=b_concat(v12997,v12998); (void)v12999;
const BV v13000=x_value; (void)v13000;
const BV v13001=b_concat(v12999,v13000); (void)v13001;
const BV v13002=bt(");"); (void)v13002;
const BV v13003=b_concat(v13001,v13002); (void)v13003;
const BV v13004=f_lineOut(v12990, v13003); (void)v13004;
const BV v13005=x_c; (void)v13005;
const BV v13006=x_k; (void)v13006;
const BV v13007=f_sibling(v13005, v13006); (void)v13007;
x_k=v13007;
}
const BV v13008=x_obj; (void)v13008;
return v13008;
}
const BV v13009=x_kind; (void)v13009;
const BV v13010=bt("IfExpr"); (void)v13010;
const BV v13011=bb(b_cmp(v13009,v13010)==0); (void)v13011;
if(v13011.i){
const BV v13012=x_e; (void)v13012;
const BV v13013=x_a; (void)v13013;
const BV v13014=f_emitValue(v13012, v13013); (void)v13014;
BV x_cond=v13014; (void)x_cond;
const BV v13015=x_e; (void)v13015;
const BV v13016=f_fresh(v13015); (void)v13016;
BV x_join=v13016; (void)x_join;
const BV v13017=x_e; (void)v13017;
const BV v13018=bt("BV "); (void)v13018;
const BV v13019=x_join; (void)v13019;
const BV v13020=b_concat(v13018,v13019); (void)v13020;
const BV v13021=bt(";if("); (void)v13021;
const BV v13022=b_concat(v13020,v13021); (void)v13022;
const BV v13023=x_cond; (void)v13023;
const BV v13024=b_concat(v13022,v13023); (void)v13024;
const BV v13025=bt(".i){"); (void)v13025;
const BV v13026=b_concat(v13024,v13025); (void)v13026;
const BV v13027=f_lineOut(v13017, v13026); (void)v13027;
const BV v13028=x_e; (void)v13028;
const BV v13029=x_b; (void)v13029;
const BV v13030=f_emitValue(v13028, v13029); (void)v13030;
BV x_yes=v13030; (void)x_yes;
const BV v13031=x_e; (void)v13031;
const BV v13032=x_join; (void)v13032;
const BV v13033=bt("="); (void)v13033;
const BV v13034=b_concat(v13032,v13033); (void)v13034;
const BV v13035=x_yes; (void)v13035;
const BV v13036=b_concat(v13034,v13035); (void)v13036;
const BV v13037=bt(";}else{"); (void)v13037;
const BV v13038=b_concat(v13036,v13037); (void)v13038;
const BV v13039=f_lineOut(v13031, v13038); (void)v13039;
const BV v13040=x_e; (void)v13040;
const BV v13041=x_c; (void)v13041;
const BV v13042=x_n; (void)v13042;
const BV v13043=b_num("3"); (void)v13043;
const BV v13044=f_child(v13041, v13042, v13043); (void)v13044;
const BV v13045=f_emitValue(v13040, v13044); (void)v13045;
BV x_no=v13045; (void)x_no;
const BV v13046=x_e; (void)v13046;
const BV v13047=x_join; (void)v13047;
const BV v13048=bt("="); (void)v13048;
const BV v13049=b_concat(v13047,v13048); (void)v13049;
const BV v13050=x_no; (void)v13050;
const BV v13051=b_concat(v13049,v13050); (void)v13051;
const BV v13052=bt(";}"); (void)v13052;
const BV v13053=b_concat(v13051,v13052); (void)v13053;
const BV v13054=f_lineOut(v13046, v13053); (void)v13054;
const BV v13055=x_e; (void)v13055;
const BV v13056=x_join; (void)v13056;
const BV v13057=f_tempValue(v13055, v13056); (void)v13057;
return v13057;
}
const BV v13058=x_kind; (void)v13058;
const BV v13059=bt("MatchExpr"); (void)v13059;
const BV v13060=bb(b_cmp(v13058,v13059)==0); (void)v13060;
if(v13060.i){
const BV v13061=x_e; (void)v13061;
const BV v13062=x_n; (void)v13062;
const BV v13063=bb(1); (void)v13063;
const BV v13064=f_emitMatch(v13061, v13062, v13063); (void)v13064;
return v13064;
}
const BV v13065=x_kind; (void)v13065;
const BV v13066=bt("TryExpr"); (void)v13066;
const BV v13067=bb(b_cmp(v13065,v13066)==0); (void)v13067;
if(v13067.i){
const BV v13068=x_e; (void)v13068;
const BV v13069=x_a; (void)v13069;
const BV v13070=f_emitValue(v13068, v13069); (void)v13070;
BV x_res=v13070; (void)x_res;
const BV v13071=x_e; (void)v13071;
const BV v13072=bt("if(!b_is_ok("); (void)v13072;
const BV v13073=x_res; (void)v13073;
const BV v13074=b_concat(v13072,v13073); (void)v13074;
const BV v13075=bt(").i)return "); (void)v13075;
const BV v13076=b_concat(v13074,v13075); (void)v13076;
const BV v13077=x_res; (void)v13077;
const BV v13078=b_concat(v13076,v13077); (void)v13078;
const BV v13079=bt(";"); (void)v13079;
const BV v13080=b_concat(v13078,v13079); (void)v13080;
const BV v13081=f_lineOut(v13071, v13080); (void)v13081;
const BV v13082=x_e; (void)v13082;
const BV v13083=bt("b_unwrap("); (void)v13083;
const BV v13084=x_res; (void)v13084;
const BV v13085=b_concat(v13083,v13084); (void)v13085;
const BV v13086=bt(")"); (void)v13086;
const BV v13087=b_concat(v13085,v13086); (void)v13087;
const BV v13088=f_tempValue(v13082, v13087); (void)v13088;
return v13088;
}
const BV v13089=x_e; (void)v13089;
const BV v13090=x_kind; (void)v13090;
const BV v13091=f_unsupported(v13089, v13090); (void)v13091;
return v13091;
return bi(0);}
BV f_emitMatch(BV x_e, BV x_n, BV x_expr){
(void)x_e;
(void)x_n;
(void)x_expr;
const BV v13092=x_e; (void)v13092;
const BV v13093=b_field(v13092,0); (void)v13093;
BV x_c=v13093; (void)x_c;
const BV v13094=x_c; (void)v13094;
const BV v13095=x_n; (void)v13095;
const BV v13096=b_num("1"); (void)v13096;
const BV v13097=f_child(v13094, v13095, v13096); (void)v13097;
BV x_subject=v13097; (void)x_subject;
const BV v13098=x_e; (void)v13098;
const BV v13099=x_subject; (void)v13099;
const BV v13100=f_emitValue(v13098, v13099); (void)v13100;
BV x_value=v13100; (void)x_value;
const BV v13101=x_c; (void)v13101;
const BV v13102=x_n; (void)v13102;
const BV v13103=b_num("2"); (void)v13103;
const BV v13104=f_child(v13101, v13102, v13103); (void)v13104;
BV x_arms=v13104; (void)x_arms;
const BV v13105=x_c; (void)v13105;
const BV v13106=x_n; (void)v13106;
const BV v13107=b_num("3"); (void)v13107;
const BV v13108=f_child(v13105, v13106, v13107); (void)v13108;
BV x_bindings=v13108; (void)x_bindings;
const BV v13109=x_c; (void)v13109;
const BV v13110=bt("enum:"); (void)v13110;
const BV v13111=x_e; (void)v13111;
const BV v13112=x_subject; (void)v13112;
const BV v13113=f_concrete(v13111, v13112); (void)v13113;
const BV v13114=f_baseType(v13113); (void)v13114;
const BV v13115=b_concat(v13110,v13114); (void)v13115;
const BV v13116=f_number(v13109, v13115); (void)v13116;
BV x_decl=v13116; (void)x_decl;
const BV v13117=x_e; (void)v13117;
const BV v13118=f_fresh(v13117); (void)v13118;
BV x_join=v13118; (void)x_join;
const BV v13119=x_expr; (void)v13119;
if(v13119.i){
const BV v13120=x_e; (void)v13120;
const BV v13121=bt("BV "); (void)v13121;
const BV v13122=x_join; (void)v13122;
const BV v13123=b_concat(v13121,v13122); (void)v13123;
const BV v13124=bt("=bi(0);"); (void)v13124;
const BV v13125=b_concat(v13123,v13124); (void)v13125;
const BV v13126=f_lineOut(v13120, v13125); (void)v13126;
}
const BV v13128=b_num("0"); (void)v13128;
const BV v13129=x_c; (void)v13129;
const BV v13130=x_arms; (void)v13130;
const BV v13131=f_arity(v13129, v13130); (void)v13131;
for(int v13127=v13128.i;v13127<v13131.i;v13127++){
BV x_i=bi(v13127); (void)x_i;
const BV v13132=x_c; (void)v13132;
const BV v13133=x_arms; (void)v13133;
const BV v13134=x_i; (void)v13134;
const BV v13135=f_child(v13132, v13133, v13134); (void)v13135;
BV x_arm=v13135; (void)x_arm;
const BV v13136=x_c; (void)v13136;
const BV v13137=x_arm; (void)v13137;
const BV v13138=b_num("1"); (void)v13138;
const BV v13139=f_atom(v13136, v13137, v13138); (void)v13139;
BV x_variant=v13139; (void)x_variant;
const BV v13140=x_c; (void)v13140;
const BV v13141=x_arm; (void)v13141;
const BV v13142=b_num("2"); (void)v13142;
const BV v13143=f_child(v13140, v13141, v13142); (void)v13143;
BV x_body=v13143; (void)x_body;
const BV v13144=bt("1"); (void)v13144;
BV x_test=v13144; (void)x_test;
const BV v13145=x_variant; (void)v13145;
const BV v13146=bt("_"); (void)v13146;
const BV v13147=bb(b_cmp(v13145,v13146)!=0); (void)v13147;
BV v13148=v13147;
if(v13147.i){
const BV v13149=x_c; (void)v13149;
const BV v13150=x_arm; (void)v13150;
const BV v13151=f_tag(v13149, v13150); (void)v13151;
const BV v13152=bt("_"); (void)v13152;
const BV v13153=bb(b_cmp(v13151,v13152)!=0); (void)v13153;
v13148=v13153;}
const BV v13154=v13148; (void)v13154;
if(v13154.i){
const BV v13155=x_c; (void)v13155;
const BV v13156=x_c; (void)v13156;
const BV v13157=x_decl; (void)v13157;
const BV v13158=b_num("2"); (void)v13158;
const BV v13159=f_child(v13156, v13157, v13158); (void)v13159;
const BV v13160=x_variant; (void)v13160;
const BV v13161=f_fieldIndex(v13155, v13159, v13160); (void)v13161;
BV x_index=v13161; (void)x_index;
const BV v13162=x_value; (void)v13162;
const BV v13163=bt(".items[0].i=="); (void)v13163;
const BV v13164=b_concat(v13162,v13163); (void)v13164;
const BV v13165=x_index; (void)v13165;
const BV v13166=b_int_to_text(v13165); (void)v13166;
const BV v13167=b_concat(v13164,v13166); (void)v13167;
x_test=v13167;
}
const BV v13168=bt(""); (void)v13168;
BV x_prefix=v13168; (void)x_prefix;
const BV v13169=x_i; (void)v13169;
const BV v13170=b_num("0"); (void)v13170;
const BV v13171=bb(b_cmp(v13169,v13170)>0); (void)v13171;
if(v13171.i){
const BV v13172=bt("else "); (void)v13172;
x_prefix=v13172;
}
const BV v13173=x_e; (void)v13173;
const BV v13174=x_prefix; (void)v13174;
const BV v13175=bt("if("); (void)v13175;
const BV v13176=b_concat(v13174,v13175); (void)v13176;
const BV v13177=x_test; (void)v13177;
const BV v13178=b_concat(v13176,v13177); (void)v13178;
const BV v13179=bt("){"); (void)v13179;
const BV v13180=b_concat(v13178,v13179); (void)v13180;
const BV v13181=f_lineOut(v13173, v13180); (void)v13181;
const BV v13182=x_c; (void)v13182;
const BV v13183=x_bindings; (void)v13183;
const BV v13184=x_i; (void)v13184;
const BV v13185=f_child(v13182, v13183, v13184); (void)v13185;
BV x_list=v13185; (void)x_list;
const BV v13187=b_num("0"); (void)v13187;
const BV v13188=x_c; (void)v13188;
const BV v13189=x_list; (void)v13189;
const BV v13190=f_arity(v13188, v13189); (void)v13190;
for(int v13186=v13187.i;v13186<v13190.i;v13186++){
BV x_j=bi(v13186); (void)x_j;
const BV v13191=x_c; (void)v13191;
const BV v13192=x_list; (void)v13192;
const BV v13193=x_j; (void)v13193;
const BV v13194=f_atom(v13191, v13192, v13193); (void)v13194;
BV x_name=v13194; (void)x_name;
const BV v13195=x_name; (void)v13195;
const BV v13196=bt("_"); (void)v13196;
const BV v13197=bb(b_cmp(v13195,v13196)!=0); (void)v13197;
if(v13197.i){
const BV v13198=x_e; (void)v13198;
const BV v13199=x_name; (void)v13199;
const BV v13200=x_value; (void)v13200;
const BV v13201=bt(".items["); (void)v13201;
const BV v13202=b_concat(v13200,v13201); (void)v13202;
const BV v13203=x_j; (void)v13203;
const BV v13204=b_num("1"); (void)v13204;
const BV v13205=bi((int32_t)((uint32_t)v13203.i+(uint32_t)v13204.i)); (void)v13205;
const BV v13206=b_int_to_text(v13205); (void)v13206;
const BV v13207=b_concat(v13202,v13206); (void)v13207;
const BV v13208=bt("]"); (void)v13208;
const BV v13209=b_concat(v13207,v13208); (void)v13209;
const BV v13210=f_slot(v13198, v13199, v13209); (void)v13210;
}
}
const BV v13211=x_expr; (void)v13211;
if(v13211.i){
const BV v13212=x_e; (void)v13212;
const BV v13213=x_body; (void)v13213;
const BV v13214=f_emitValue(v13212, v13213); (void)v13214;
BV x_item=v13214; (void)x_item;
const BV v13215=x_e; (void)v13215;
const BV v13216=x_join; (void)v13216;
const BV v13217=bt("="); (void)v13217;
const BV v13218=b_concat(v13216,v13217); (void)v13218;
const BV v13219=x_item; (void)v13219;
const BV v13220=b_concat(v13218,v13219); (void)v13220;
const BV v13221=bt(";"); (void)v13221;
const BV v13222=b_concat(v13220,v13221); (void)v13222;
const BV v13223=f_lineOut(v13215, v13222); (void)v13223;
}else{
const BV v13224=x_e; (void)v13224;
const BV v13225=x_body; (void)v13225;
const BV v13226=f_emitBlock(v13224, v13225); (void)v13226;
}
const BV v13227=x_e; (void)v13227;
const BV v13228=bt("}"); (void)v13228;
const BV v13229=f_lineOut(v13227, v13228); (void)v13229;
}
const BV v13230=x_expr; (void)v13230;
if(v13230.i){
const BV v13231=x_e; (void)v13231;
const BV v13232=x_join; (void)v13232;
const BV v13233=f_tempValue(v13231, v13232); (void)v13233;
return v13233;
}
const BV v13234=bt("bi(0)"); (void)v13234;
return v13234;
return bi(0);}
BV f_emitStatement(BV x_e, BV x_n){
(void)x_e;
(void)x_n;
const BV v13235=x_e; (void)v13235;
const BV v13236=b_field(v13235,0); (void)v13236;
BV x_c=v13236; (void)x_c;
const BV v13237=x_c; (void)v13237;
const BV v13238=x_n; (void)v13238;
const BV v13239=f_tag(v13237, v13238); (void)v13239;
BV x_kind=v13239; (void)x_kind;
const BV v13240=x_c; (void)v13240;
const BV v13241=x_n; (void)v13241;
const BV v13242=b_num("1"); (void)v13242;
const BV v13243=f_child(v13240, v13241, v13242); (void)v13243;
BV x_a=v13243; (void)x_a;
const BV v13244=x_c; (void)v13244;
const BV v13245=x_n; (void)v13245;
const BV v13246=b_num("2"); (void)v13246;
const BV v13247=f_child(v13244, v13245, v13246); (void)v13247;
BV x_b=v13247; (void)x_b;
const BV v13248=x_c; (void)v13248;
const BV v13249=x_n; (void)v13249;
const BV v13250=b_num("3"); (void)v13250;
const BV v13251=f_child(v13248, v13249, v13250); (void)v13251;
BV x_d=v13251; (void)x_d;
const BV v13252=x_c; (void)v13252;
const BV v13253=b_field(v13252,0); (void)v13253;
const BV v13254=x_a; (void)v13254;
const BV v13255=b_at(v13253,v13254); (void)v13255;
BV x_name=v13255; (void)x_name;
const BV v13256=x_kind; (void)v13256;
const BV v13257=bt("LetStmt"); (void)v13257;
const BV v13258=bb(b_cmp(v13256,v13257)==0); (void)v13258;
if(v13258.i){
const BV v13259=x_c; (void)v13259;
const BV v13260=x_n; (void)v13260;
const BV v13261=b_num("2"); (void)v13261;
const BV v13262=f_typeAt(v13259, v13260, v13261); (void)v13262;
BV x_ty=v13262; (void)x_ty;
const BV v13263=x_ty; (void)v13263;
const BV v13264=f_unsignedType(v13263); (void)v13264;
if(v13264.i){
const BV v13265=x_e; (void)v13265;
const BV v13266=x_ty; (void)v13266;
const BV v13267=f_unsupported(v13265, v13266); (void)v13267;
return bi(0);
}
const BV v13268=x_e; (void)v13268;
const BV v13269=x_name; (void)v13269;
const BV v13270=x_e; (void)v13270;
const BV v13271=x_d; (void)v13271;
const BV v13272=f_emitValue(v13270, v13271); (void)v13272;
const BV v13273=f_slot(v13268, v13269, v13272); (void)v13273;
}else{
const BV v13274=x_kind; (void)v13274;
const BV v13275=bt("AssignStmt"); (void)v13275;
const BV v13276=bb(b_cmp(v13274,v13275)==0); (void)v13276;
if(v13276.i){
const BV v13277=x_e; (void)v13277;
const BV v13278=x_b; (void)v13278;
const BV v13279=f_emitValue(v13277, v13278); (void)v13279;
BV x_value=v13279; (void)x_value;
const BV v13280=x_e; (void)v13280;
const BV v13281=x_name; (void)v13281;
const BV v13282=x_value; (void)v13282;
const BV v13283=f_bindingWrite(v13280, v13281, v13282); (void)v13283;
}else{
const BV v13284=x_kind; (void)v13284;
const BV v13285=bt("DerefAssignStmt"); (void)v13285;
const BV v13286=bb(b_cmp(v13284,v13285)==0); (void)v13286;
if(v13286.i){
const BV v13287=x_e; (void)v13287;
const BV v13288=x_a; (void)v13288;
const BV v13289=f_emitValue(v13287, v13288); (void)v13289;
BV x_refValue=v13289; (void)x_refValue;
const BV v13290=x_e; (void)v13290;
const BV v13291=x_b; (void)v13291;
const BV v13292=f_emitValue(v13290, v13291); (void)v13292;
BV x_value=v13292; (void)x_value;
const BV v13293=x_e; (void)v13293;
const BV v13294=bt("b_store("); (void)v13294;
const BV v13295=x_refValue; (void)v13295;
const BV v13296=b_concat(v13294,v13295); (void)v13296;
const BV v13297=bt(","); (void)v13297;
const BV v13298=b_concat(v13296,v13297); (void)v13298;
const BV v13299=x_value; (void)v13299;
const BV v13300=b_concat(v13298,v13299); (void)v13300;
const BV v13301=bt(");"); (void)v13301;
const BV v13302=b_concat(v13300,v13301); (void)v13302;
const BV v13303=f_lineOut(v13293, v13302); (void)v13303;
}else{
const BV v13304=x_kind; (void)v13304;
const BV v13305=bt("FieldAssignStmt"); (void)v13305;
const BV v13306=bb(b_cmp(v13304,v13305)==0); (void)v13306;
if(v13306.i){
const BV v13307=x_c; (void)v13307;
const BV v13308=x_a; (void)v13308;
const BV v13309=b_num("1"); (void)v13309;
const BV v13310=f_child(v13307, v13308, v13309); (void)v13310;
BV x_root=v13310; (void)x_root;
const BV v13311=x_c; (void)v13311;
const BV v13312=x_root; (void)v13312;
const BV v13313=f_tag(v13311, v13312); (void)v13313;
const BV v13314=bt("DerefExpr"); (void)v13314;
const BV v13315=bb(b_cmp(v13313,v13314)==0); (void)v13315;
BV v13316=v13315;
if(!v13315.i){
const BV v13317=x_e; (void)v13317;
const BV v13318=x_root; (void)v13318;
const BV v13319=f_concrete(v13317, v13318); (void)v13319;
const BV v13320=f_isRef(v13319); (void)v13320;
v13316=v13320;}
const BV v13321=v13316; (void)v13321;
if(v13321.i){
const BV v13322=x_e; (void)v13322;
const BV v13323=x_a; (void)v13323;
const BV v13324=bt("1"); (void)v13324;
const BV v13325=f_emitAddress(v13322, v13323, v13324); (void)v13325;
BV x_refValue=v13325; (void)x_refValue;
const BV v13326=x_e; (void)v13326;
const BV v13327=x_b; (void)v13327;
const BV v13328=f_emitValue(v13326, v13327); (void)v13328;
BV x_value=v13328; (void)x_value;
const BV v13329=x_e; (void)v13329;
const BV v13330=bt("b_store("); (void)v13330;
const BV v13331=x_refValue; (void)v13331;
const BV v13332=b_concat(v13330,v13331); (void)v13332;
const BV v13333=bt(","); (void)v13333;
const BV v13334=b_concat(v13332,v13333); (void)v13334;
const BV v13335=x_value; (void)v13335;
const BV v13336=b_concat(v13334,v13335); (void)v13336;
const BV v13337=bt(");"); (void)v13337;
const BV v13338=b_concat(v13336,v13337); (void)v13338;
const BV v13339=f_lineOut(v13329, v13338); (void)v13339;
}else{
const BV v13340=x_c; (void)v13340;
const BV v13341=x_root; (void)v13341;
const BV v13342=f_tag(v13340, v13341); (void)v13342;
const BV v13343=bt("NameExpr"); (void)v13343;
const BV v13344=bb(b_cmp(v13342,v13343)!=0); (void)v13344;
if(v13344.i){
const BV v13345=x_e; (void)v13345;
const BV v13346=bt("nested record writes"); (void)v13346;
const BV v13347=f_unsupported(v13345, v13346); (void)v13347;
return bi(0);
}
const BV v13348=x_c; (void)v13348;
const BV v13349=x_root; (void)v13349;
const BV v13350=b_num("1"); (void)v13350;
const BV v13351=f_atom(v13348, v13349, v13350); (void)v13351;
BV x_obj=v13351; (void)x_obj;
const BV v13352=x_e; (void)v13352;
const BV v13353=x_root; (void)v13353;
const BV v13354=x_c; (void)v13354;
const BV v13355=x_a; (void)v13355;
const BV v13356=b_num("2"); (void)v13356;
const BV v13357=f_atom(v13354, v13355, v13356); (void)v13357;
const BV v13358=f_projection(v13352, v13353, v13357); (void)v13358;
BV x_field=v13358; (void)x_field;
const BV v13359=x_e; (void)v13359;
const BV v13360=x_b; (void)v13360;
const BV v13361=f_emitValue(v13359, v13360); (void)v13361;
BV x_value=v13361; (void)x_value;
const BV v13362=x_e; (void)v13362;
const BV v13363=x_obj; (void)v13363;
const BV v13364=bt("b_with("); (void)v13364;
const BV v13365=x_e; (void)v13365;
const BV v13366=x_obj; (void)v13366;
const BV v13367=f_bindingRead(v13365, v13366); (void)v13367;
const BV v13368=b_concat(v13364,v13367); (void)v13368;
const BV v13369=bt(","); (void)v13369;
const BV v13370=b_concat(v13368,v13369); (void)v13370;
const BV v13371=x_field; (void)v13371;
const BV v13372=b_concat(v13370,v13371); (void)v13372;
const BV v13373=bt(","); (void)v13373;
const BV v13374=b_concat(v13372,v13373); (void)v13374;
const BV v13375=x_value; (void)v13375;
const BV v13376=b_concat(v13374,v13375); (void)v13376;
const BV v13377=bt(")"); (void)v13377;
const BV v13378=b_concat(v13376,v13377); (void)v13378;
const BV v13379=f_bindingWrite(v13362, v13363, v13378); (void)v13379;
}
}else{
const BV v13380=x_kind; (void)v13380;
const BV v13381=bt("IndexAssignStmt"); (void)v13381;
const BV v13382=bb(b_cmp(v13380,v13381)==0); (void)v13382;
if(v13382.i){
const BV v13383=x_e; (void)v13383;
const BV v13384=x_c; (void)v13384;
const BV v13385=x_a; (void)v13385;
const BV v13386=b_num("1"); (void)v13386;
const BV v13387=f_child(v13384, v13385, v13386); (void)v13387;
const BV v13388=f_emitObject(v13383, v13387); (void)v13388;
BV x_obj=v13388; (void)x_obj;
const BV v13389=x_e; (void)v13389;
const BV v13390=x_c; (void)v13390;
const BV v13391=x_a; (void)v13391;
const BV v13392=b_num("2"); (void)v13392;
const BV v13393=f_child(v13390, v13391, v13392); (void)v13393;
const BV v13394=f_emitValue(v13389, v13393); (void)v13394;
BV x_key=v13394; (void)x_key;
const BV v13395=x_e; (void)v13395;
const BV v13396=x_b; (void)v13396;
const BV v13397=f_emitValue(v13395, v13396); (void)v13397;
BV x_value=v13397; (void)x_value;
const BV v13398=x_e; (void)v13398;
const BV v13399=bt("b_put("); (void)v13399;
const BV v13400=x_obj; (void)v13400;
const BV v13401=b_concat(v13399,v13400); (void)v13401;
const BV v13402=bt(","); (void)v13402;
const BV v13403=b_concat(v13401,v13402); (void)v13403;
const BV v13404=x_key; (void)v13404;
const BV v13405=b_concat(v13403,v13404); (void)v13405;
const BV v13406=bt(","); (void)v13406;
const BV v13407=b_concat(v13405,v13406); (void)v13407;
const BV v13408=x_value; (void)v13408;
const BV v13409=b_concat(v13407,v13408); (void)v13409;
const BV v13410=bt(");"); (void)v13410;
const BV v13411=b_concat(v13409,v13410); (void)v13411;
const BV v13412=f_lineOut(v13398, v13411); (void)v13412;
}else{
const BV v13413=x_kind; (void)v13413;
const BV v13414=bt("ReturnStmt"); (void)v13414;
const BV v13415=bb(b_cmp(v13413,v13414)==0); (void)v13415;
if(v13415.i){
const BV v13416=x_e; (void)v13416;
const BV v13417=x_a; (void)v13417;
const BV v13418=f_emitValue(v13416, v13417); (void)v13418;
BV x_value=v13418; (void)x_value;
const BV v13419=x_e; (void)v13419;
const BV v13420=bt("return "); (void)v13420;
const BV v13421=x_value; (void)v13421;
const BV v13422=b_concat(v13420,v13421); (void)v13422;
const BV v13423=bt(";"); (void)v13423;
const BV v13424=b_concat(v13422,v13423); (void)v13424;
const BV v13425=f_lineOut(v13419, v13424); (void)v13425;
}else{
const BV v13426=x_kind; (void)v13426;
const BV v13427=bt("ExprStmt"); (void)v13427;
const BV v13428=bb(b_cmp(v13426,v13427)==0); (void)v13428;
if(v13428.i){
const BV v13429=x_e; (void)v13429;
const BV v13430=x_a; (void)v13430;
const BV v13431=f_emitValue(v13429, v13430); (void)v13431;
}else{
const BV v13432=x_kind; (void)v13432;
const BV v13433=bt("IfStmt"); (void)v13433;
const BV v13434=bb(b_cmp(v13432,v13433)==0); (void)v13434;
if(v13434.i){
const BV v13435=x_e; (void)v13435;
const BV v13436=x_a; (void)v13436;
const BV v13437=f_emitValue(v13435, v13436); (void)v13437;
BV x_cond=v13437; (void)x_cond;
const BV v13438=x_e; (void)v13438;
const BV v13439=bt("if("); (void)v13439;
const BV v13440=x_cond; (void)v13440;
const BV v13441=b_concat(v13439,v13440); (void)v13441;
const BV v13442=bt(".i){"); (void)v13442;
const BV v13443=b_concat(v13441,v13442); (void)v13443;
const BV v13444=f_lineOut(v13438, v13443); (void)v13444;
const BV v13445=x_e; (void)v13445;
const BV v13446=x_b; (void)v13446;
const BV v13447=f_emitBlock(v13445, v13446); (void)v13447;
const BV v13448=x_c; (void)v13448;
const BV v13449=x_d; (void)v13449;
const BV v13450=f_tag(v13448, v13449); (void)v13450;
const BV v13451=bt("Block"); (void)v13451;
const BV v13452=bb(b_cmp(v13450,v13451)==0); (void)v13452;
if(v13452.i){
const BV v13453=x_e; (void)v13453;
const BV v13454=bt("}else{"); (void)v13454;
const BV v13455=f_lineOut(v13453, v13454); (void)v13455;
const BV v13456=x_e; (void)v13456;
const BV v13457=x_d; (void)v13457;
const BV v13458=f_emitBlock(v13456, v13457); (void)v13458;
}
const BV v13459=x_e; (void)v13459;
const BV v13460=bt("}"); (void)v13460;
const BV v13461=f_lineOut(v13459, v13460); (void)v13461;
}else{
const BV v13462=x_kind; (void)v13462;
const BV v13463=bt("WhileStmt"); (void)v13463;
const BV v13464=bb(b_cmp(v13462,v13463)==0); (void)v13464;
if(v13464.i){
const BV v13465=x_e; (void)v13465;
const BV v13466=bt("for(;;){"); (void)v13466;
const BV v13467=f_lineOut(v13465, v13466); (void)v13467;
const BV v13468=x_e; (void)v13468;
const BV v13469=x_a; (void)v13469;
const BV v13470=f_emitValue(v13468, v13469); (void)v13470;
BV x_cond=v13470; (void)x_cond;
const BV v13471=x_e; (void)v13471;
const BV v13472=bt("if(!"); (void)v13472;
const BV v13473=x_cond; (void)v13473;
const BV v13474=b_concat(v13472,v13473); (void)v13474;
const BV v13475=bt(".i)break;"); (void)v13475;
const BV v13476=b_concat(v13474,v13475); (void)v13476;
const BV v13477=f_lineOut(v13471, v13476); (void)v13477;
const BV v13478=x_e; (void)v13478;
const BV v13479=x_b; (void)v13479;
const BV v13480=f_emitBlock(v13478, v13479); (void)v13480;
const BV v13481=x_e; (void)v13481;
const BV v13482=bt("}"); (void)v13482;
const BV v13483=f_lineOut(v13481, v13482); (void)v13483;
}else{
const BV v13484=x_kind; (void)v13484;
const BV v13485=bt("ForStmt"); (void)v13485;
const BV v13486=bb(b_cmp(v13484,v13485)==0); (void)v13486;
if(v13486.i){
const BV v13487=x_e; (void)v13487;
const BV v13488=f_fresh(v13487); (void)v13488;
BV x_index=v13488; (void)x_index;
const BV v13489=x_c; (void)v13489;
const BV v13490=x_b; (void)v13490;
const BV v13491=f_tag(v13489, v13490); (void)v13491;
const BV v13492=bt("RangeExpr"); (void)v13492;
const BV v13493=bb(b_cmp(v13491,v13492)==0); (void)v13493;
if(v13493.i){
const BV v13494=x_e; (void)v13494;
const BV v13495=x_c; (void)v13495;
const BV v13496=x_b; (void)v13496;
const BV v13497=b_num("1"); (void)v13497;
const BV v13498=f_child(v13495, v13496, v13497); (void)v13498;
const BV v13499=f_emitValue(v13494, v13498); (void)v13499;
BV x_lo=v13499; (void)x_lo;
const BV v13500=x_e; (void)v13500;
const BV v13501=x_c; (void)v13501;
const BV v13502=x_b; (void)v13502;
const BV v13503=b_num("2"); (void)v13503;
const BV v13504=f_child(v13501, v13502, v13503); (void)v13504;
const BV v13505=f_emitValue(v13500, v13504); (void)v13505;
BV x_hi=v13505; (void)x_hi;
const BV v13506=x_e; (void)v13506;
const BV v13507=bt("for(int "); (void)v13507;
const BV v13508=x_index; (void)v13508;
const BV v13509=b_concat(v13507,v13508); (void)v13509;
const BV v13510=bt("="); (void)v13510;
const BV v13511=b_concat(v13509,v13510); (void)v13511;
const BV v13512=x_lo; (void)v13512;
const BV v13513=b_concat(v13511,v13512); (void)v13513;
const BV v13514=bt(".i;"); (void)v13514;
const BV v13515=b_concat(v13513,v13514); (void)v13515;
const BV v13516=x_index; (void)v13516;
const BV v13517=b_concat(v13515,v13516); (void)v13517;
const BV v13518=bt("<"); (void)v13518;
const BV v13519=b_concat(v13517,v13518); (void)v13519;
const BV v13520=x_hi; (void)v13520;
const BV v13521=b_concat(v13519,v13520); (void)v13521;
const BV v13522=bt(".i;"); (void)v13522;
const BV v13523=b_concat(v13521,v13522); (void)v13523;
const BV v13524=x_index; (void)v13524;
const BV v13525=b_concat(v13523,v13524); (void)v13525;
const BV v13526=bt("++){"); (void)v13526;
const BV v13527=b_concat(v13525,v13526); (void)v13527;
const BV v13528=f_lineOut(v13506, v13527); (void)v13528;
const BV v13529=x_e; (void)v13529;
const BV v13530=x_name; (void)v13530;
const BV v13531=bt("bi("); (void)v13531;
const BV v13532=x_index; (void)v13532;
const BV v13533=b_concat(v13531,v13532); (void)v13533;
const BV v13534=bt(")"); (void)v13534;
const BV v13535=b_concat(v13533,v13534); (void)v13535;
const BV v13536=f_slot(v13529, v13530, v13535); (void)v13536;
}else{
const BV v13537=x_e; (void)v13537;
const BV v13538=x_b; (void)v13538;
const BV v13539=f_emitValue(v13537, v13538); (void)v13539;
BV x_array=v13539; (void)x_array;
const BV v13540=x_e; (void)v13540;
const BV v13541=bt("for(int "); (void)v13541;
const BV v13542=x_index; (void)v13542;
const BV v13543=b_concat(v13541,v13542); (void)v13543;
const BV v13544=bt("=0;"); (void)v13544;
const BV v13545=b_concat(v13543,v13544); (void)v13545;
const BV v13546=x_index; (void)v13546;
const BV v13547=b_concat(v13545,v13546); (void)v13547;
const BV v13548=bt("<"); (void)v13548;
const BV v13549=b_concat(v13547,v13548); (void)v13549;
const BV v13550=x_array; (void)v13550;
const BV v13551=b_concat(v13549,v13550); (void)v13551;
const BV v13552=bt(".len;"); (void)v13552;
const BV v13553=b_concat(v13551,v13552); (void)v13553;
const BV v13554=x_index; (void)v13554;
const BV v13555=b_concat(v13553,v13554); (void)v13555;
const BV v13556=bt("++){"); (void)v13556;
const BV v13557=b_concat(v13555,v13556); (void)v13557;
const BV v13558=f_lineOut(v13540, v13557); (void)v13558;
const BV v13559=x_e; (void)v13559;
const BV v13560=x_name; (void)v13560;
const BV v13561=x_array; (void)v13561;
const BV v13562=bt(".items["); (void)v13562;
const BV v13563=b_concat(v13561,v13562); (void)v13563;
const BV v13564=x_index; (void)v13564;
const BV v13565=b_concat(v13563,v13564); (void)v13565;
const BV v13566=bt("]"); (void)v13566;
const BV v13567=b_concat(v13565,v13566); (void)v13567;
const BV v13568=f_slot(v13559, v13560, v13567); (void)v13568;
}
const BV v13569=x_e; (void)v13569;
const BV v13570=x_d; (void)v13570;
const BV v13571=f_emitBlock(v13569, v13570); (void)v13571;
const BV v13572=x_e; (void)v13572;
const BV v13573=bt("}"); (void)v13573;
const BV v13574=f_lineOut(v13572, v13573); (void)v13574;
}else{
const BV v13575=x_kind; (void)v13575;
const BV v13576=bt("BreakStmt"); (void)v13576;
const BV v13577=bb(b_cmp(v13575,v13576)==0); (void)v13577;
if(v13577.i){
const BV v13578=x_e; (void)v13578;
const BV v13579=bt("break;"); (void)v13579;
const BV v13580=f_lineOut(v13578, v13579); (void)v13580;
}else{
const BV v13581=x_kind; (void)v13581;
const BV v13582=bt("ContinueStmt"); (void)v13582;
const BV v13583=bb(b_cmp(v13581,v13582)==0); (void)v13583;
if(v13583.i){
const BV v13584=x_e; (void)v13584;
const BV v13585=bt("continue;"); (void)v13585;
const BV v13586=f_lineOut(v13584, v13585); (void)v13586;
}else{
const BV v13587=x_kind; (void)v13587;
const BV v13588=bt("MatchStmt"); (void)v13588;
const BV v13589=bb(b_cmp(v13587,v13588)==0); (void)v13589;
if(v13589.i){
const BV v13590=x_e; (void)v13590;
const BV v13591=x_n; (void)v13591;
const BV v13592=bb(0); (void)v13592;
const BV v13593=f_emitMatch(v13590, v13591, v13592); (void)v13593;
}else{
const BV v13594=x_e; (void)v13594;
const BV v13595=x_kind; (void)v13595;
const BV v13596=f_unsupported(v13594, v13595); (void)v13596;
}
}
}
}
}
}
}
}
}
}
}
}
}
return bi(0);}
BV f_emitBlock(BV x_e, BV x_body){
(void)x_e;
(void)x_body;
const BV v13597=x_e; (void)v13597;
const BV v13598=b_field(v13597,0); (void)v13598;
const BV v13599=x_e; (void)v13599;
const BV v13600=b_field(v13599,0); (void)v13600;
const BV v13601=x_body; (void)v13601;
const BV v13602=b_num("1"); (void)v13602;
const BV v13603=f_child(v13600, v13601, v13602); (void)v13603;
const BV v13604=b_num("0"); (void)v13604;
const BV v13605=f_child(v13598, v13603, v13604); (void)v13605;
BV x_item=v13605; (void)x_item;
for(;;){
const BV v13606=x_item; (void)v13606;
const BV v13607=b_num("0"); (void)v13607;
const BV v13608=bb(b_cmp(v13606,v13607)!=0); (void)v13608;
BV v13609=v13608;
if(v13608.i){
const BV v13610=x_e; (void)v13610;
const BV v13611=b_field(v13610,0); (void)v13611;
const BV v13612=b_field(v13611,3); (void)v13612;
const BV v13613=bt("!"); (void)v13613;
const BV v13614=b_at(v13612,v13613); (void)v13614;
const BV v13615=bt(""); (void)v13615;
const BV v13616=bb(b_cmp(v13614,v13615)==0); (void)v13616;
v13609=v13616;}
const BV v13617=v13609; (void)v13617;
if(!v13617.i)break;
const BV v13618=x_e; (void)v13618;
const BV v13619=x_item; (void)v13619;
const BV v13620=f_emitStatement(v13618, v13619); (void)v13620;
const BV v13621=x_e; (void)v13621;
const BV v13622=b_field(v13621,0); (void)v13622;
const BV v13623=x_item; (void)v13623;
const BV v13624=f_sibling(v13622, v13623); (void)v13624;
x_item=v13624;
}
return bi(0);}
BV f_emitFunction(BV x_e, BV x_n, BV x_prototype){
(void)x_e;
(void)x_n;
(void)x_prototype;
const BV v13625=x_e; (void)v13625;
const BV v13626=b_field(v13625,0); (void)v13626;
BV x_c=v13626; (void)x_c;
const BV v13627=x_c; (void)v13627;
const BV v13628=x_n; (void)v13628;
const BV v13629=b_num("1"); (void)v13629;
const BV v13630=f_atom(v13627, v13628, v13629); (void)v13630;
BV x_name=v13630; (void)x_name;
const BV v13631=x_c; (void)v13631;
const BV v13632=x_n; (void)v13632;
const BV v13633=b_num("2"); (void)v13633;
const BV v13634=f_child(v13631, v13632, v13633); (void)v13634;
BV x_params=v13634; (void)x_params;
const BV v13635=x_e; (void)v13635;
const BV v13636=b_field(v13635,4); (void)v13636;
const BV v13637=b_num("0"); (void)v13637;
const BV v13638=bb(b_cmp(v13636,v13637)==0); (void)v13638;
BV v13639=v13638;
if(v13638.i){
const BV v13640=x_c; (void)v13640;
const BV v13641=x_c; (void)v13641;
const BV v13642=x_n; (void)v13642;
const BV v13643=b_num("5"); (void)v13643;
const BV v13644=f_child(v13641, v13642, v13643); (void)v13644;
const BV v13645=f_arity(v13640, v13644); (void)v13645;
const BV v13646=b_num("0"); (void)v13646;
const BV v13647=bb(b_cmp(v13645,v13646)>0); (void)v13647;
v13639=v13647;}
const BV v13648=v13639; (void)v13648;
if(v13648.i){
return bi(0);
}
const BV v13649=x_c; (void)v13649;
const BV v13650=x_n; (void)v13650;
const BV v13651=b_num("8"); (void)v13651;
const BV v13652=f_atom(v13649, v13650, v13651); (void)v13652;
const BV v13653=bt("true"); (void)v13653;
const BV v13654=bb(b_cmp(v13652,v13653)==0); (void)v13654;
if(v13654.i){
const BV v13655=x_e; (void)v13655;
const BV v13656=bt("async functions"); (void)v13656;
const BV v13657=f_unsupported(v13655, v13656); (void)v13657;
return bi(0);
}
const BV v13658=x_name; (void)v13658;
const BV v13659=bt("main"); (void)v13659;
const BV v13660=bb(b_cmp(v13658,v13659)==0); (void)v13660;
BV v13661=v13660;
if(v13660.i){
const BV v13662=x_c; (void)v13662;
const BV v13663=x_params; (void)v13663;
const BV v13664=f_arity(v13662, v13663); (void)v13664;
const BV v13665=b_num("0"); (void)v13665;
const BV v13666=bb(b_cmp(v13664,v13665)!=0); (void)v13666;
BV v13667=v13666;
if(!v13666.i){
const BV v13668=x_c; (void)v13668;
const BV v13669=x_n; (void)v13669;
const BV v13670=b_num("3"); (void)v13670;
const BV v13671=f_typeAt(v13668, v13669, v13670); (void)v13671;
const BV v13672=bt("Int32"); (void)v13672;
const BV v13673=bb(b_cmp(v13671,v13672)!=0); (void)v13673;
BV v13674=v13673;
if(v13673.i){
const BV v13675=x_c; (void)v13675;
const BV v13676=x_n; (void)v13676;
const BV v13677=b_num("3"); (void)v13677;
const BV v13678=f_typeAt(v13675, v13676, v13677); (void)v13678;
const BV v13679=bt("Unit"); (void)v13679;
const BV v13680=bb(b_cmp(v13678,v13679)!=0); (void)v13680;
v13674=v13680;}
const BV v13681=v13674; (void)v13681;
v13667=v13681;}
const BV v13682=v13667; (void)v13682;
v13661=v13682;}
const BV v13683=v13661; (void)v13683;
if(v13683.i){
const BV v13684=x_e; (void)v13684;
const BV v13685=bt("main signature"); (void)v13685;
const BV v13686=f_unsupported(v13684, v13685); (void)v13686;
return bi(0);
}
const BV v13687=bt(""); (void)v13687;
BV x_args=v13687; (void)x_args;
const BV v13688=x_c; (void)v13688;
const BV v13689=x_params; (void)v13689;
const BV v13690=b_num("0"); (void)v13690;
const BV v13691=f_child(v13688, v13689, v13690); (void)v13691;
BV x_p=v13691; (void)x_p;
for(;;){
const BV v13692=x_p; (void)v13692;
const BV v13693=b_num("0"); (void)v13693;
const BV v13694=bb(b_cmp(v13692,v13693)!=0); (void)v13694;
if(!v13694.i)break;
const BV v13695=x_args; (void)v13695;
const BV v13696=bt("BV x_"); (void)v13696;
const BV v13697=x_c; (void)v13697;
const BV v13698=x_p; (void)v13698;
const BV v13699=b_num("1"); (void)v13699;
const BV v13700=f_atom(v13697, v13698, v13699); (void)v13700;
const BV v13701=b_concat(v13696,v13700); (void)v13701;
const BV v13702=f_appendType(v13695, v13701); (void)v13702;
x_args=v13702;
const BV v13703=x_c; (void)v13703;
const BV v13704=x_p; (void)v13704;
const BV v13705=f_sibling(v13703, v13704); (void)v13705;
x_p=v13705;
}
const BV v13706=x_args; (void)v13706;
const BV v13707=bt(""); (void)v13707;
const BV v13708=bb(b_cmp(v13706,v13707)==0); (void)v13708;
if(v13708.i){
const BV v13709=bt("void"); (void)v13709;
x_args=v13709;
}
const BV v13710=bt("f_"); (void)v13710;
const BV v13711=x_name; (void)v13711;
const BV v13712=b_concat(v13710,v13711); (void)v13712;
BV x_symbol=v13712; (void)x_symbol;
const BV v13713=x_e; (void)v13713;
const BV v13714=b_field(v13713,4); (void)v13714;
const BV v13715=b_num("0"); (void)v13715;
const BV v13716=bb(b_cmp(v13714,v13715)!=0); (void)v13716;
if(v13716.i){
const BV v13717=bt("g_"); (void)v13717;
const BV v13718=x_e; (void)v13718;
const BV v13719=b_field(v13718,4); (void)v13719;
const BV v13720=b_int_to_text(v13719); (void)v13720;
const BV v13721=b_concat(v13717,v13720); (void)v13721;
const BV v13722=bt("_"); (void)v13722;
const BV v13723=b_concat(v13721,v13722); (void)v13723;
const BV v13724=x_name; (void)v13724;
const BV v13725=b_concat(v13723,v13724); (void)v13725;
x_symbol=v13725;
}
const BV v13726=bt("BV "); (void)v13726;
const BV v13727=x_symbol; (void)v13727;
const BV v13728=b_concat(v13726,v13727); (void)v13728;
const BV v13729=bt("("); (void)v13729;
const BV v13730=b_concat(v13728,v13729); (void)v13730;
const BV v13731=x_args; (void)v13731;
const BV v13732=b_concat(v13730,v13731); (void)v13732;
const BV v13733=bt(")"); (void)v13733;
const BV v13734=b_concat(v13732,v13733); (void)v13734;
BV x_signature=v13734; (void)x_signature;
const BV v13735=x_prototype; (void)v13735;
if(v13735.i){
const BV v13736=x_e; (void)v13736;
const BV v13737=x_signature; (void)v13737;
const BV v13738=bt(";"); (void)v13738;
const BV v13739=b_concat(v13737,v13738); (void)v13739;
const BV v13740=f_lineOut(v13736, v13739); (void)v13740;
return bi(0);
}
const BV v13741=x_e; (void)v13741;
const BV v13742=x_n; (void)v13742;
const BV v13743=f_prepareCells(v13741, v13742); (void)v13743;
const BV v13744=x_e; (void)v13744;
const BV v13745=x_signature; (void)v13745;
const BV v13746=bt("{"); (void)v13746;
const BV v13747=b_concat(v13745,v13746); (void)v13747;
const BV v13748=f_lineOut(v13744, v13747); (void)v13748;
const BV v13749=x_c; (void)v13749;
const BV v13750=x_params; (void)v13750;
const BV v13751=b_num("0"); (void)v13751;
const BV v13752=f_child(v13749, v13750, v13751); (void)v13752;
x_p=v13752;
for(;;){
const BV v13753=x_p; (void)v13753;
const BV v13754=b_num("0"); (void)v13754;
const BV v13755=bb(b_cmp(v13753,v13754)!=0); (void)v13755;
if(!v13755.i)break;
const BV v13756=x_c; (void)v13756;
const BV v13757=x_p; (void)v13757;
const BV v13758=b_num("1"); (void)v13758;
const BV v13759=f_atom(v13756, v13757, v13758); (void)v13759;
BV x_param=v13759; (void)x_param;
const BV v13760=x_e; (void)v13760;
const BV v13761=x_param; (void)v13761;
const BV v13762=f_needsCell(v13760, v13761); (void)v13762;
if(v13762.i){
const BV v13763=x_e; (void)v13763;
const BV v13764=bt("x_"); (void)v13764;
const BV v13765=x_param; (void)v13765;
const BV v13766=b_concat(v13764,v13765); (void)v13766;
const BV v13767=bt("=b_cell(x_"); (void)v13767;
const BV v13768=b_concat(v13766,v13767); (void)v13768;
const BV v13769=x_param; (void)v13769;
const BV v13770=b_concat(v13768,v13769); (void)v13770;
const BV v13771=bt(");"); (void)v13771;
const BV v13772=b_concat(v13770,v13771); (void)v13772;
const BV v13773=f_lineOut(v13763, v13772); (void)v13773;
}
const BV v13774=x_e; (void)v13774;
const BV v13775=bt("(void)x_"); (void)v13775;
const BV v13776=x_param; (void)v13776;
const BV v13777=b_concat(v13775,v13776); (void)v13777;
const BV v13778=bt(";"); (void)v13778;
const BV v13779=b_concat(v13777,v13778); (void)v13779;
const BV v13780=f_lineOut(v13774, v13779); (void)v13780;
const BV v13781=x_c; (void)v13781;
const BV v13782=x_p; (void)v13782;
const BV v13783=f_sibling(v13781, v13782); (void)v13783;
x_p=v13783;
}
const BV v13784=x_e; (void)v13784;
const BV v13785=x_c; (void)v13785;
const BV v13786=x_n; (void)v13786;
const BV v13787=b_num("4"); (void)v13787;
const BV v13788=f_child(v13785, v13786, v13787); (void)v13788;
const BV v13789=f_emitBlock(v13784, v13788); (void)v13789;
const BV v13790=x_e; (void)v13790;
const BV v13791=bt("return bi(0);}"); (void)v13791;
const BV v13792=f_lineOut(v13790, v13791); (void)v13792;
return bi(0);}
BV f_emitProgram(BV x_c){
(void)x_c;
BV v13793=b_group(B_RECORD,5);
const BV v13794=x_c; (void)v13794;
v13793.items[0]=v13794;
const BV v13795=b_map(); (void)v13795;
const BV v13796=b_num("0"); (void)v13796;
const BV v13797=bt(""); (void)v13797;
b_put(v13795,v13796,v13797);
v13793.items[1]=v13795;
const BV v13798=b_map(); (void)v13798;
const BV v13799=bt("line"); (void)v13799;
const BV v13800=b_num("0"); (void)v13800;
b_put(v13798,v13799,v13800);
const BV v13801=bt("id"); (void)v13801;
const BV v13802=b_num("0"); (void)v13802;
b_put(v13798,v13801,v13802);
const BV v13803=bt("count"); (void)v13803;
const BV v13804=b_num("0"); (void)v13804;
b_put(v13798,v13803,v13804);
v13793.items[2]=v13798;
const BV v13805=b_map(); (void)v13805;
const BV v13806=bt("#"); (void)v13806;
const BV v13807=bt(""); (void)v13807;
b_put(v13805,v13806,v13807);
v13793.items[3]=v13805;
const BV v13808=b_num("0"); (void)v13808;
v13793.items[4]=v13808;
const BV v13809=v13793; (void)v13809;
BV x_e=v13809; (void)x_e;
BV v13811=b_group(B_ARRAY,7);
const BV v13812=b_num("5"); (void)v13812;
v13811.items[0]=v13812;
const BV v13813=b_num("7"); (void)v13813;
v13811.items[1]=v13813;
const BV v13814=b_num("8"); (void)v13814;
v13811.items[2]=v13814;
const BV v13815=b_num("9"); (void)v13815;
v13811.items[3]=v13815;
const BV v13816=b_num("10"); (void)v13816;
v13811.items[4]=v13816;
const BV v13817=b_num("11"); (void)v13817;
v13811.items[5]=v13817;
const BV v13818=b_num("12"); (void)v13818;
v13811.items[6]=v13818;
const BV v13819=v13811; (void)v13819;
for(int v13810=0;v13810<v13819.len;v13810++){
BV x_index=v13819.items[v13810]; (void)x_index;
const BV v13820=x_c; (void)v13820;
const BV v13821=x_c; (void)v13821;
const BV v13822=b_num("1"); (void)v13822;
const BV v13823=x_index; (void)v13823;
const BV v13824=f_child(v13821, v13822, v13823); (void)v13824;
const BV v13825=b_num("0"); (void)v13825;
const BV v13826=f_child(v13820, v13824, v13825); (void)v13826;
BV x_first=v13826; (void)x_first;
const BV v13827=x_first; (void)v13827;
const BV v13828=b_num("0"); (void)v13828;
const BV v13829=bb(b_cmp(v13827,v13828)!=0); (void)v13829;
if(v13829.i){
const BV v13830=x_e; (void)v13830;
const BV v13831=x_c; (void)v13831;
const BV v13832=x_first; (void)v13832;
const BV v13833=f_tag(v13831, v13832); (void)v13833;
const BV v13834=f_unsupported(v13830, v13833); (void)v13834;
}
}
const BV v13835=x_e; (void)v13835;
const BV v13836=bt("#include \"lf_boot.h\""); (void)v13836;
const BV v13837=f_lineOut(v13835, v13836); (void)v13837;
const BV v13839=b_num("0"); (void)v13839;
const BV v13840=b_num("2"); (void)v13840;
for(int v13838=v13839.i;v13838<v13840.i;v13838++){
BV x_passIndex=bi(v13838); (void)x_passIndex;
const BV v13841=x_c; (void)v13841;
const BV v13842=x_c; (void)v13842;
const BV v13843=b_num("1"); (void)v13843;
const BV v13844=b_num("1"); (void)v13844;
const BV v13845=f_child(v13842, v13843, v13844); (void)v13845;
const BV v13846=b_num("0"); (void)v13846;
const BV v13847=f_child(v13841, v13845, v13846); (void)v13847;
BV x_f=v13847; (void)x_f;
for(;;){
const BV v13848=x_f; (void)v13848;
const BV v13849=b_num("0"); (void)v13849;
const BV v13850=bb(b_cmp(v13848,v13849)!=0); (void)v13850;
BV v13851=v13850;
if(v13850.i){
const BV v13852=x_c; (void)v13852;
const BV v13853=b_field(v13852,3); (void)v13853;
const BV v13854=bt("!"); (void)v13854;
const BV v13855=b_at(v13853,v13854); (void)v13855;
const BV v13856=bt(""); (void)v13856;
const BV v13857=bb(b_cmp(v13855,v13856)==0); (void)v13857;
v13851=v13857;}
const BV v13858=v13851; (void)v13858;
if(!v13858.i)break;
const BV v13859=x_c; (void)v13859;
const BV v13860=bt("fn:"); (void)v13860;
const BV v13861=x_c; (void)v13861;
const BV v13862=x_f; (void)v13862;
const BV v13863=b_num("1"); (void)v13863;
const BV v13864=f_atom(v13861, v13862, v13863); (void)v13864;
const BV v13865=b_concat(v13860,v13864); (void)v13865;
const BV v13866=f_number(v13859, v13865); (void)v13866;
const BV v13867=x_f; (void)v13867;
const BV v13868=bb(b_cmp(v13866,v13867)!=0); (void)v13868;
if(v13868.i){
const BV v13869=x_e; (void)v13869;
const BV v13870=bt("duplicate function"); (void)v13870;
const BV v13871=f_unsupported(v13869, v13870); (void)v13871;
}
const BV v13872=x_e; (void)v13872;
const BV v13873=x_f; (void)v13873;
const BV v13874=x_passIndex; (void)v13874;
const BV v13875=b_num("0"); (void)v13875;
const BV v13876=bb(b_cmp(v13874,v13875)==0); (void)v13876;
const BV v13877=f_emitFunction(v13872, v13873, v13876); (void)v13877;
const BV v13878=x_c; (void)v13878;
const BV v13879=x_f; (void)v13879;
const BV v13880=f_sibling(v13878, v13879); (void)v13880;
x_f=v13880;
}
}
const BV v13881=b_num("1"); (void)v13881;
BV x_id=v13881; (void)x_id;
for(;;){
const BV v13882=x_id; (void)v13882;
const BV v13883=x_e; (void)v13883;
const BV v13884=b_field(v13883,2); (void)v13884;
const BV v13885=bt("count"); (void)v13885;
const BV v13886=b_at(v13884,v13885); (void)v13886;
const BV v13887=bb(b_cmp(v13882,v13886)<=0); (void)v13887;
BV v13888=v13887;
if(v13887.i){
const BV v13889=x_c; (void)v13889;
const BV v13890=b_field(v13889,3); (void)v13890;
const BV v13891=bt("!"); (void)v13891;
const BV v13892=b_at(v13890,v13891); (void)v13892;
const BV v13893=bt(""); (void)v13893;
const BV v13894=bb(b_cmp(v13892,v13893)==0); (void)v13894;
v13888=v13894;}
const BV v13895=v13888; (void)v13895;
if(!v13895.i)break;
const BV v13896=x_e; (void)v13896;
const BV v13897=b_field(v13896,2); (void)v13897;
const BV v13898=bt("decl:"); (void)v13898;
const BV v13899=x_id; (void)v13899;
const BV v13900=b_int_to_text(v13899); (void)v13900;
const BV v13901=b_concat(v13898,v13900); (void)v13901;
const BV v13902=b_at(v13897,v13901); (void)v13902;
BV x_decl=v13902; (void)x_decl;
const BV v13903=x_c; (void)v13903;
const BV v13904=x_decl; (void)v13904;
const BV v13905=b_num("5"); (void)v13905;
const BV v13906=f_child(v13903, v13904, v13905); (void)v13906;
BV x_params=v13906; (void)x_params;
const BV v13907=b_map(); (void)v13907;
const BV v13908=bt("#"); (void)v13908;
const BV v13909=bt(""); (void)v13909;
b_put(v13907,v13908,v13909);
BV x_mapping=v13907; (void)x_mapping;
const BV v13911=b_num("0"); (void)v13911;
const BV v13912=x_c; (void)v13912;
const BV v13913=x_params; (void)v13913;
const BV v13914=f_arity(v13912, v13913); (void)v13914;
for(int v13910=v13911.i;v13910<v13914.i;v13910++){
BV x_i=bi(v13910); (void)x_i;
const BV v13915=x_c; (void)v13915;
const BV v13916=x_params; (void)v13916;
const BV v13917=x_i; (void)v13917;
const BV v13918=f_atom(v13915, v13916, v13917); (void)v13918;
BV x_param=v13918; (void)x_param;
const BV v13919=x_mapping; (void)v13919;
const BV v13920=x_param; (void)v13920;
const BV v13921=x_c; (void)v13921;
const BV v13922=bt("inst:"); (void)v13922;
const BV v13923=x_id; (void)v13923;
const BV v13924=b_int_to_text(v13923); (void)v13924;
const BV v13925=b_concat(v13922,v13924); (void)v13925;
const BV v13926=bt(":"); (void)v13926;
const BV v13927=b_concat(v13925,v13926); (void)v13927;
const BV v13928=x_param; (void)v13928;
const BV v13929=b_concat(v13927,v13928); (void)v13929;
const BV v13930=f_fact(v13921, v13929); (void)v13930;
b_put(v13919,v13920,v13930);
}
BV v13931=b_group(B_RECORD,5);
const BV v13932=x_c; (void)v13932;
v13931.items[0]=v13932;
const BV v13933=x_e; (void)v13933;
const BV v13934=b_field(v13933,1); (void)v13934;
v13931.items[1]=v13934;
const BV v13935=x_e; (void)v13935;
const BV v13936=b_field(v13935,2); (void)v13936;
v13931.items[2]=v13936;
const BV v13937=x_mapping; (void)v13937;
v13931.items[3]=v13937;
const BV v13938=x_id; (void)v13938;
v13931.items[4]=v13938;
const BV v13939=v13931; (void)v13939;
BV x_inner=v13939; (void)x_inner;
const BV v13940=x_inner; (void)v13940;
const BV v13941=x_decl; (void)v13941;
const BV v13942=bb(0); (void)v13942;
const BV v13943=f_emitFunction(v13940, v13941, v13942); (void)v13943;
const BV v13944=x_id; (void)v13944;
const BV v13945=b_num("1"); (void)v13945;
const BV v13946=bi((int32_t)((uint32_t)v13944.i+(uint32_t)v13945.i)); (void)v13946;
x_id=v13946;
}
const BV v13947=x_e; (void)v13947;
const BV v13948=bt("int main(int argc,char **argv){b_start(argc,argv);return f_main().i;}"); (void)v13948;
const BV v13949=f_lineOut(v13947, v13948); (void)v13949;
const BV v13950=x_e; (void)v13950;
const BV v13951=b_field(v13950,2); (void)v13951;
const BV v13952=bt("line"); (void)v13952;
const BV v13953=b_at(v13951,v13952); (void)v13953;
BV x_end=v13953; (void)x_end;
const BV v13955=b_num("1"); (void)v13955;
const BV v13956=x_e; (void)v13956;
const BV v13957=b_field(v13956,2); (void)v13957;
const BV v13958=bt("count"); (void)v13958;
const BV v13959=b_at(v13957,v13958); (void)v13959;
const BV v13960=b_num("1"); (void)v13960;
const BV v13961=bi((int32_t)((uint32_t)v13959.i+(uint32_t)v13960.i)); (void)v13961;
for(int v13954=v13955.i;v13954<v13961.i;v13954++){
BV x_i=bi(v13954); (void)x_i;
BV v13962=b_group(B_RECORD,5);
const BV v13963=x_c; (void)v13963;
v13962.items[0]=v13963;
const BV v13964=x_e; (void)v13964;
const BV v13965=b_field(v13964,1); (void)v13965;
v13962.items[1]=v13965;
const BV v13966=x_e; (void)v13966;
const BV v13967=b_field(v13966,2); (void)v13967;
v13962.items[2]=v13967;
const BV v13968=x_e; (void)v13968;
const BV v13969=b_field(v13968,3); (void)v13969;
v13962.items[3]=v13969;
const BV v13970=x_i; (void)v13970;
v13962.items[4]=v13970;
const BV v13971=v13962; (void)v13971;
BV x_proto=v13971; (void)x_proto;
const BV v13972=x_proto; (void)v13972;
const BV v13973=x_e; (void)v13973;
const BV v13974=b_field(v13973,2); (void)v13974;
const BV v13975=bt("decl:"); (void)v13975;
const BV v13976=x_i; (void)v13976;
const BV v13977=b_int_to_text(v13976); (void)v13977;
const BV v13978=b_concat(v13975,v13977); (void)v13978;
const BV v13979=b_at(v13974,v13978); (void)v13979;
const BV v13980=bb(1); (void)v13980;
const BV v13981=f_emitFunction(v13972, v13979, v13980); (void)v13981;
}
const BV v13982=x_c; (void)v13982;
const BV v13983=b_field(v13982,3); (void)v13983;
const BV v13984=bt("!"); (void)v13984;
const BV v13985=b_at(v13983,v13984); (void)v13985;
const BV v13986=bt(""); (void)v13986;
const BV v13987=bb(b_cmp(v13985,v13986)!=0); (void)v13987;
if(v13987.i){
const BV v13988=bt("err "); (void)v13988;
const BV v13989=x_c; (void)v13989;
const BV v13990=b_field(v13989,3); (void)v13990;
const BV v13991=bt("!"); (void)v13991;
const BV v13992=b_at(v13990,v13991); (void)v13992;
const BV v13993=b_concat(v13988,v13992); (void)v13993;
const BV v13994=b_print(v13993); (void)v13994;
const BV v13995=b_num("1"); (void)v13995;
return v13995;
}
const BV v13996=x_e; (void)v13996;
const BV v13997=b_field(v13996,1); (void)v13997;
const BV v13998=b_num("0"); (void)v13998;
const BV v13999=b_at(v13997,v13998); (void)v13999;
const BV v14000=b_print(v13999); (void)v14000;
const BV v14002=x_end; (void)v14002;
const BV v14003=x_e; (void)v14003;
const BV v14004=b_field(v14003,2); (void)v14004;
const BV v14005=bt("line"); (void)v14005;
const BV v14006=b_at(v14004,v14005); (void)v14006;
for(int v14001=v14002.i;v14001<v14006.i;v14001++){
BV x_i=bi(v14001); (void)x_i;
const BV v14007=x_e; (void)v14007;
const BV v14008=b_field(v14007,1); (void)v14008;
const BV v14009=x_i; (void)v14009;
const BV v14010=b_at(v14008,v14009); (void)v14010;
const BV v14011=b_print(v14010); (void)v14011;
}
const BV v14013=b_num("1"); (void)v14013;
const BV v14014=x_end; (void)v14014;
for(int v14012=v14013.i;v14012<v14014.i;v14012++){
BV x_i=bi(v14012); (void)x_i;
const BV v14015=x_e; (void)v14015;
const BV v14016=b_field(v14015,1); (void)v14016;
const BV v14017=x_i; (void)v14017;
const BV v14018=b_at(v14016,v14017); (void)v14018;
const BV v14019=b_print(v14018); (void)v14019;
}
const BV v14020=b_num("0"); (void)v14020;
return v14020;
return bi(0);}
BV f_main(void){
const BV v14021=b_program_args(); (void)v14021;
BV x_args=v14021; (void)x_args;
const BV v14022=x_args; (void)v14022;
const BV v14023=b_len(v14022); (void)v14023;
const BV v14024=b_num("0"); (void)v14024;
const BV v14025=bb(b_cmp(v14023,v14024)==0); (void)v14025;
if(v14025.i){
const BV v14026=bt("usage: lanflow_front <file.lf> [--ast|--check|--borrow|--emit-c]"); (void)v14026;
const BV v14027=b_print(v14026); (void)v14027;
const BV v14028=b_num("2"); (void)v14028;
return v14028;
}
const BV v14029=b_file_cap(); (void)v14029;
BV x_cap=v14029; (void)x_cap;
const BV v14030=x_cap; (void)v14030;
const BV v14031=x_args; (void)v14031;
const BV v14032=b_num("0"); (void)v14032;
const BV v14033=b_at(v14031,v14032); (void)v14033;
const BV v14034=b_read_file(v14030, v14033); (void)v14034;
BV x_result=v14034; (void)x_result;
const BV v14035=x_result; (void)v14035;
const BV v14036=b_is_ok(v14035); (void)v14036;
const BV v14037=bb(!v14036.i); (void)v14037;
if(v14037.i){
const BV v14038=bt("err line=1"); (void)v14038;
const BV v14039=b_print(v14038); (void)v14039;
const BV v14040=b_num("1"); (void)v14040;
return v14040;
}
const BV v14041=x_result; (void)v14041;
const BV v14042=b_unwrap(v14041); (void)v14042;
const BV v14043=f_parse(v14042); (void)v14043;
BV x_s=v14043; (void)x_s;
const BV v14044=x_s; (void)v14044;
const BV v14045=b_field(v14044,7); (void)v14045;
const BV v14046=b_num("0"); (void)v14046;
const BV v14047=bb(b_cmp(v14045,v14046)!=0); (void)v14047;
if(v14047.i){
const BV v14048=bt("err line="); (void)v14048;
const BV v14049=x_s; (void)v14049;
const BV v14050=b_field(v14049,7); (void)v14050;
const BV v14051=b_int_to_text(v14050); (void)v14051;
const BV v14052=b_concat(v14048,v14051); (void)v14052;
const BV v14053=b_print(v14052); (void)v14053;
const BV v14054=b_num("1"); (void)v14054;
return v14054;
}
const BV v14055=x_args; (void)v14055;
const BV v14056=b_len(v14055); (void)v14056;
const BV v14057=b_num("1"); (void)v14057;
const BV v14058=bb(b_cmp(v14056,v14057)>0); (void)v14058;
if(v14058.i){
const BV v14059=x_args; (void)v14059;
const BV v14060=b_num("1"); (void)v14060;
const BV v14061=b_at(v14059,v14060); (void)v14061;
const BV v14062=bt("--check"); (void)v14062;
const BV v14063=bb(b_cmp(v14061,v14062)==0); (void)v14063;
BV v14064=v14063;
if(!v14063.i){
const BV v14065=x_args; (void)v14065;
const BV v14066=b_num("1"); (void)v14066;
const BV v14067=b_at(v14065,v14066); (void)v14067;
const BV v14068=bt("--borrow"); (void)v14068;
const BV v14069=bb(b_cmp(v14067,v14068)==0); (void)v14069;
v14064=v14069;}
const BV v14070=v14064; (void)v14070;
BV v14071=v14070;
if(!v14070.i){
const BV v14072=x_args; (void)v14072;
const BV v14073=b_num("1"); (void)v14073;
const BV v14074=b_at(v14072,v14073); (void)v14074;
const BV v14075=bt("--emit-c"); (void)v14075;
const BV v14076=bb(b_cmp(v14074,v14075)==0); (void)v14076;
v14071=v14076;}
const BV v14077=v14071; (void)v14077;
if(v14077.i){
const BV v14078=x_s; (void)v14078;
const BV v14079=b_field(v14078,12); (void)v14079;
const BV v14080=f_indexTree(v14079); (void)v14080;
BV x_c=v14080; (void)x_c;
const BV v14081=x_c; (void)v14081;
const BV v14082=f_checkTree(v14081); (void)v14082;
BV x_diagnostic=v14082; (void)x_diagnostic;
const BV v14083=x_diagnostic; (void)v14083;
const BV v14084=bt(""); (void)v14084;
const BV v14085=bb(b_cmp(v14083,v14084)==0); (void)v14085;
BV v14086=v14085;
if(v14085.i){
const BV v14087=x_args; (void)v14087;
const BV v14088=b_num("1"); (void)v14088;
const BV v14089=b_at(v14087,v14088); (void)v14089;
const BV v14090=bt("--check"); (void)v14090;
const BV v14091=bb(b_cmp(v14089,v14090)!=0); (void)v14091;
v14086=v14091;}
const BV v14092=v14086; (void)v14092;
if(v14092.i){
const BV v14093=x_c; (void)v14093;
const BV v14094=f_checkLoans(v14093); (void)v14094;
x_diagnostic=v14094;
}
const BV v14095=x_diagnostic; (void)v14095;
const BV v14096=bt(""); (void)v14096;
const BV v14097=bb(b_cmp(v14095,v14096)==0); (void)v14097;
BV v14098=v14097;
if(v14097.i){
const BV v14099=x_args; (void)v14099;
const BV v14100=b_num("1"); (void)v14100;
const BV v14101=b_at(v14099,v14100); (void)v14101;
const BV v14102=bt("--emit-c"); (void)v14102;
const BV v14103=bb(b_cmp(v14101,v14102)==0); (void)v14103;
v14098=v14103;}
const BV v14104=v14098; (void)v14104;
if(v14104.i){
const BV v14105=x_c; (void)v14105;
const BV v14106=f_emitProgram(v14105); (void)v14106;
return v14106;
}
const BV v14107=x_diagnostic; (void)v14107;
const BV v14108=bt(""); (void)v14108;
const BV v14109=bb(b_cmp(v14107,v14108)!=0); (void)v14109;
if(v14109.i){
const BV v14110=bt("err "); (void)v14110;
const BV v14111=x_diagnostic; (void)v14111;
const BV v14112=b_concat(v14110,v14111); (void)v14112;
const BV v14113=b_print(v14112); (void)v14113;
const BV v14114=b_num("1"); (void)v14114;
return v14114;
}
const BV v14115=bt("ok"); (void)v14115;
const BV v14116=b_print(v14115); (void)v14116;
const BV v14117=b_num("0"); (void)v14117;
return v14117;
}
const BV v14118=x_args; (void)v14118;
const BV v14119=b_num("1"); (void)v14119;
const BV v14120=b_at(v14118,v14119); (void)v14120;
const BV v14121=bt("--ast"); (void)v14121;
const BV v14122=bb(b_cmp(v14120,v14121)!=0); (void)v14122;
if(v14122.i){
const BV v14123=b_num("2"); (void)v14123;
return v14123;
}
const BV v14124=x_s; (void)v14124;
const BV v14125=b_field(v14124,12); (void)v14125;
const BV v14126=b_print(v14125); (void)v14126;
const BV v14127=b_num("0"); (void)v14127;
return v14127;
}
const BV v14128=bt("ok tokens="); (void)v14128;
const BV v14129=x_s; (void)v14129;
const BV v14130=b_field(v14129,6); (void)v14130;
const BV v14131=b_int_to_text(v14130); (void)v14131;
const BV v14132=b_concat(v14128,v14131); (void)v14132;
const BV v14133=bt(" fns="); (void)v14133;
const BV v14134=b_concat(v14132,v14133); (void)v14134;
const BV v14135=x_s; (void)v14135;
const BV v14136=b_field(v14135,8); (void)v14136;
const BV v14137=b_int_to_text(v14136); (void)v14137;
const BV v14138=b_concat(v14134,v14137); (void)v14138;
const BV v14139=bt(" records="); (void)v14139;
const BV v14140=b_concat(v14138,v14139); (void)v14140;
const BV v14141=x_s; (void)v14141;
const BV v14142=b_field(v14141,9); (void)v14142;
const BV v14143=b_int_to_text(v14142); (void)v14143;
const BV v14144=b_concat(v14140,v14143); (void)v14144;
const BV v14145=bt(" enums="); (void)v14145;
const BV v14146=b_concat(v14144,v14145); (void)v14146;
const BV v14147=x_s; (void)v14147;
const BV v14148=b_field(v14147,10); (void)v14148;
const BV v14149=b_int_to_text(v14148); (void)v14149;
const BV v14150=b_concat(v14146,v14149); (void)v14150;
const BV v14151=bt(" pipelines="); (void)v14151;
const BV v14152=b_concat(v14150,v14151); (void)v14152;
const BV v14153=x_s; (void)v14153;
const BV v14154=b_field(v14153,11); (void)v14154;
const BV v14155=b_int_to_text(v14154); (void)v14155;
const BV v14156=b_concat(v14152,v14155); (void)v14156;
const BV v14157=b_print(v14156); (void)v14157;
const BV v14158=b_num("0"); (void)v14158;
return v14158;
return bi(0);}
int main(int argc,char **argv){b_start(argc,argv);return f_main().i;}

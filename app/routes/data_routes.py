from flask import Blueprint, request, jsonify
data_bp = Blueprint('data_bp', __name__)

@data_bp.route('/ping', methods=['GET'])
def ping():
    return jsonify({'ok': True, 'msg': 'data route alive'})
